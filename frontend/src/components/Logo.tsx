import { BookOpenCheck } from 'lucide-react';

export function Logo({ size = 'md' }: { size?: 'sm' | 'md' | 'lg' }) {
  const iconSize = size === 'sm' ? 'h-5 w-5' : size === 'lg' ? 'h-7 w-7' : 'h-6 w-6';
  const boxSize = size === 'sm' ? 'h-8 w-8' : size === 'lg' ? 'h-11 w-11' : 'h-9 w-9';
  const textSize = size === 'sm' ? 'text-base' : size === 'lg' ? 'text-xl' : 'text-lg';

  return (
    <div className="flex items-center gap-2.5">
      <div
        className={`flex ${boxSize} items-center justify-center rounded-xl bg-indigo-600 text-white shadow-sm`}
      >
        <BookOpenCheck className={iconSize} />
      </div>
      <div className="flex flex-col leading-none">
        <span className={`${textSize} font-semibold tracking-tight text-slate-900`}>
          KnowBase <span className="text-indigo-600">AI</span>
        </span>
      </div>
    </div>
  );
}
