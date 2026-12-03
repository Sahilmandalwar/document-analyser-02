from pathlib import Path
import shutil
import tempfile
import pymupdf
import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.db import chroma as chroma_module
from app.main import app
from app.services import auth_service, chat_service, document_service, retrieval_service


class InMemoryCursor:
    def __init__(self, docs: list[dict]):
        self._docs = list(docs)

    def sort(self, field: str, direction: int):
        reverse = direction == -1
        self._docs.sort(key=lambda d: d.get(field, ""), reverse=reverse)
        return self

    def __iter__(self):
        return iter(self._docs)


class InMemoryCollection:
    def __init__(self):
        self.rows: list[dict] = []

    def _matches(self, row: dict, query: dict) -> bool:
        for k, v in query.items():
            if isinstance(v, dict):
                if "$in" in v and row.get(k) not in v["$in"]:
                    return False
            elif row.get(k) != v:
                return False
        return True

    def create_index(self, *args, **kwargs):
        return None

    def find_one(self, query: dict, projection: dict | None = None):
        for row in self.rows:
            if self._matches(row, query):
                return dict(row)
        return None

    def find(self, query: dict, projection: dict | None = None):
        matched = [dict(row) for row in self.rows if self._matches(row, query)]
        return InMemoryCursor(matched)

    def insert_one(self, doc: dict):
        self.rows.append(dict(doc))

    def insert_many(self, docs: list[dict]):
        for doc in docs:
            self.rows.append(dict(doc))

    def update_one(self, query: dict, update: dict):
        for row in self.rows:
            if self._matches(row, query):
                if "$set" in update:
                    row.update(update["$set"])
                return

    def update_many(self, query: dict, update: dict):
        for row in self.rows:
            if self._matches(row, query):
                if "$pull" in update:
                    for field, val in update["$pull"].items():
                        if isinstance(row.get(field), list):
                            row[field] = [x for x in row[field] if x != val]

    def delete_one(self, query: dict):
        class Result:
            def __init__(self, count: int):
                self.deleted_count = count

        for idx, row in enumerate(self.rows):
            if self._matches(row, query):
                self.rows.pop(idx)
                return Result(1)
        return Result(0)

    def delete_many(self, query: dict):
        self.rows = [row for row in self.rows if not self._matches(row, query)]


class InMemoryDatabase:
    def __init__(self):
        self.collections = {
            "users": InMemoryCollection(),
            "documents": InMemoryCollection(),
            "conversations": InMemoryCollection(),
            "messages": InMemoryCollection(),
        }

    def __getitem__(self, name: str) -> InMemoryCollection:
        return self.collections[name]


def create_sample_pdf(text_pages: list[str]) -> bytes:
    doc = pymupdf.open()
    for page_text in text_pages:
        page = doc.new_page()
        page.insert_text((72, 72), page_text)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


@pytest.fixture()
def isolated_env(monkeypatch):
    temp_dir = Path(tempfile.mkdtemp(prefix="knowbase_test_"))
    upload_dir = temp_dir / "uploads"
    chroma_dir = temp_dir / "chroma"
    upload_dir.mkdir(parents=True, exist_ok=True)
    chroma_dir.mkdir(parents=True, exist_ok=True)

    settings = get_settings()
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(upload_dir))
    monkeypatch.setattr(settings, "CHROMA_PATH", str(chroma_dir))

    fake_db = InMemoryDatabase()
    monkeypatch.setattr(auth_service, "get_database", lambda: fake_db)
    monkeypatch.setattr(document_service, "get_database", lambda: fake_db)
    monkeypatch.setattr(retrieval_service, "get_database", lambda: fake_db)
    monkeypatch.setattr(chat_service, "get_database", lambda: fake_db)

    # Reset ChromaDB singleton so it uses the isolated temp directory
    chroma_module._chroma_client = None
    chroma_module._collection = None

    # Stub Gemini generation to verify grounded prompt & citations deterministically
    from app.rag import pipeline as pipeline_module

    def fake_gemini(prompt: str) -> str:
        assert "DOCUMENT CONTEXT:" in prompt
        assert "USER QUESTION:" in prompt
        return "Based on the uploaded documents [source_1], the answer is grounded in the retrieved context."

    monkeypatch.setattr(pipeline_module, "generate_grounded_answer", fake_gemini)

    yield {"temp_dir": temp_dir, "chroma_dir": chroma_dir, "db": fake_db}

    chroma_module._chroma_client = None
    chroma_module._collection = None
    shutil.rmtree(temp_dir, ignore_errors=True)


def test_full_knowbase_workflows(isolated_env):
    client_a = TestClient(app)
    client_b = TestClient(app)

    # Scenario 1 & 6: Register and login two separate users
    reg_a = client_a.post(
        "/api/v1/auth/register",
        json={"name": "Alice Smith", "email": "alice@example.com", "password": "Password123"},
    )
    assert reg_a.status_code == 201
    assert reg_a.json()["success"] is True

    login_a = client_a.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "Password123"},
    )
    assert login_a.status_code == 200
    assert "knowbase_access_token" in login_a.cookies

    me_a = client_a.get("/api/v1/auth/me")
    assert me_a.status_code == 200
    assert me_a.json()["data"]["user"]["email"] == "alice@example.com"

    # Upload a multi-page PDF for Alice
    pdf_bytes = create_sample_pdf(
        [
            "Operating Systems Overview: A process is a program in execution.",
            "The four necessary conditions for deadlock are mutual exclusion, hold and wait, no preemption, and circular wait.",
        ]
    )
    upload_pdf = client_a.post(
        "/api/v1/documents/upload",
        files={"file": ("operating_systems.pdf", pdf_bytes, "application/pdf")},
    )
    assert upload_pdf.status_code == 201
    pdf_doc = upload_pdf.json()["data"]["document"]
    assert pdf_doc["status"] == "READY"
    assert pdf_doc["total_pages"] == 2
    assert pdf_doc["total_chunks"] >= 2

    # Ask a relevant question about deadlock
    ask_pdf = client_a.post(
        "/api/v1/chat/ask",
        json={
            "question": "What are the four conditions of deadlock?",
            "document_ids": [pdf_doc["id"]],
            "conversation_id": None,
        },
    )
    assert ask_pdf.status_code == 200
    ask_data = ask_pdf.json()["data"]
    assert ask_data["context_found"] is True
    assert len(ask_data["sources"]) >= 1
    assert ask_data["sources"][0]["filename"] == "operating_systems.pdf"
    assert ask_data["sources"][0]["page_number"] == 2
    assert isinstance(ask_data["sources"][0]["distance"], float)
    conv_id = ask_data["conversation_id"]

    # Scenario 2: Upload a TXT file and query it
    txt_content = b"Kubernetes pods are the smallest deployable units of computing in a cluster."
    upload_txt = client_a.post(
        "/api/v1/documents/upload",
        files={"file": ("k8s_notes.txt", txt_content, "text/plain")},
    )
    assert upload_txt.status_code == 201
    txt_doc = upload_txt.json()["data"]["document"]
    assert txt_doc["status"] == "READY"

    ask_txt = client_a.post(
        "/api/v1/chat/ask",
        json={
            "question": "What is the smallest deployable unit in Kubernetes?",
            "document_ids": [txt_doc["id"]],
            "conversation_id": None,
        },
    )
    assert ask_txt.status_code == 200
    assert ask_txt.json()["data"]["context_found"] is True
    assert ask_txt.json()["data"]["sources"][0]["filename"] == "k8s_notes.txt"

    # Scenario 3: Ask an unrelated question -> controlled no-context response
    ask_unrelated = client_a.post(
        "/api/v1/chat/ask",
        json={
            "question": "How do you bake a sourdough chocolate croissant from scratch?",
            "document_ids": [],
            "conversation_id": conv_id,
        },
    )
    assert ask_unrelated.status_code == 200
    assert ask_unrelated.json()["data"]["context_found"] is False
    assert ask_unrelated.json()["data"]["sources"] == []

    # Scenario 4: Verify multiple conversations & message persistence
    convs_resp = client_a.get("/api/v1/chat/conversations")
    assert convs_resp.status_code == 200
    assert len(convs_resp.json()["data"]["conversations"]) == 2

    conv_detail = client_a.get(f"/api/v1/chat/conversations/{conv_id}")
    assert conv_detail.status_code == 200
    assert len(conv_detail.json()["data"]["messages"]) == 4  # 2 user + 2 assistant

    # Scenario 6: User B cannot access or query User A's documents or conversations
    client_b.post(
        "/api/v1/auth/register",
        json={"name": "Bob Jones", "email": "bob@example.com", "password": "Password123"},
    )
    client_b.post(
        "/api/v1/auth/login",
        json={"email": "bob@example.com", "password": "Password123"},
    )
    assert client_b.get(f"/api/v1/documents/{pdf_doc['id']}").status_code == 403
    assert client_b.delete(f"/api/v1/documents/{pdf_doc['id']}").status_code == 403
    assert client_b.get(f"/api/v1/chat/conversations/{conv_id}").status_code == 403
    assert (
        client_b.post(
            "/api/v1/chat/ask",
            json={"question": "What is deadlock?", "document_ids": [pdf_doc["id"]], "conversation_id": None},
        ).status_code
        == 403
    )

    # Scenario 7: Simulate backend restart -> ChromaDB persists vectors on disk
    chroma_module._chroma_client = None
    chroma_module._collection = None
    assert chroma_module.count_document_chunks(user_id=pdf_doc["user_id"], document_id=pdf_doc["id"]) >= 2

    # Scenario 5: Delete document -> vectors and metadata removed
    del_resp = client_a.delete(f"/api/v1/documents/{pdf_doc['id']}")
    assert del_resp.status_code == 200
    assert chroma_module.count_document_chunks(user_id=pdf_doc["user_id"], document_id=pdf_doc["id"]) == 0
    remaining_docs = client_a.get("/api/v1/documents").json()["data"]["documents"]
    assert all(d["id"] != pdf_doc["id"] for d in remaining_docs)
