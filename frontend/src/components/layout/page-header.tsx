interface PageHeaderProps {
  eyebrow: string;
  title: string;
  description: string;
}

export function PageHeader({ eyebrow, title, description }: PageHeaderProps) {
  return (
    <header className="mb-8 grid gap-3 sm:mb-10 sm:grid-cols-[minmax(0,1fr)_16rem] sm:items-end sm:gap-10">
      <div className="min-w-0">
        <p className="text-[11px] font-medium uppercase tracking-[0.22em] text-zinc-400">
          {eyebrow}
        </p>
        <h1 className="mt-3 text-4xl font-semibold tracking-tight text-zinc-950 sm:text-5xl">
          {title}
        </h1>
      </div>
      <p className="max-w-xs text-sm leading-relaxed text-zinc-500 sm:justify-self-end sm:pb-1.5 sm:text-right">
        {description}
      </p>
    </header>
  );
}
