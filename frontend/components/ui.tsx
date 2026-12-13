export function Num({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return <span className={`num ${className}`}>{children}</span>;
}

export function WaterShell({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return (
    <section className={`water-card rounded-3xl ${className}`}>
      <span className="water-card__glass" aria-hidden />
      <span className="water-card__drop" aria-hidden />
      <span className="water-card__drop" aria-hidden />
      <div className="water-card__body">{children}</div>
    </section>
  );
}

export function Panel({ title, children, action }: { title: string; children: React.ReactNode; action?: React.ReactNode }) {
  return (
    <WaterShell className="p-5">
      <header className="mb-4 flex items-center justify-between gap-3">
        <h2 className="text-sm font-medium tracking-tight text-[#1A1F1C]">{title}</h2>
        {action}
      </header>
      {children}
    </WaterShell>
  );
}

const mark: Record<string, string> = {
  GREEN: "bg-[#15803D]",
  AMBER: "bg-[#B45309]",
  RED: "bg-[#B91C1C]",
  SLATE: "bg-[#64726A]",
};

const ink: Record<string, string> = {
  GREEN: "text-[#15803D]",
  AMBER: "text-[#B45309]",
  RED: "text-[#B91C1C]",
  SLATE: "text-muted",
};

export function StatusBadge({ status, children }: { status: string; children?: React.ReactNode }) {
  return (
    <span className={`inline-flex items-center gap-1.5 text-xs font-medium ${ink[status] || ink.SLATE}`}>
      <span className={`h-1.5 w-1.5 shrink-0 rounded-full ${mark[status] || mark.SLATE}`} />
      {children || status}
    </span>
  );
}

export function gateAccent(status: string) {
  if (status === "RED") return "border-l-[#B91C1C]";
  if (status === "GREEN") return "border-l-[#15803D]";
  if (status === "AMBER") return "border-l-[#B45309]";
  return "border-l-line";
}

export function gateDot(status: string) {
  return mark[status] || mark.SLATE;
}
