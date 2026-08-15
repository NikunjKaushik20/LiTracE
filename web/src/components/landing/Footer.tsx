export function Footer() {
  return (
    <footer className="border-t border-border-muted">
      <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-3 px-6 py-8 text-xs text-text-faint sm:flex-row">
        <p>
          LitTrac<span className="text-accent">E</span> — literature review, done properly.
        </p>
        <p>Citations retrieved live from Semantic Scholar and arXiv.</p>
      </div>
    </footer>
  );
}
