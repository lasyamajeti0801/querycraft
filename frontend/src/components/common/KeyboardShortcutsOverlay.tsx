export function KeyboardShortcutsOverlay({ open, onClose }: { open: boolean; onClose: () => void }) {
  if (!open) return null;
  return (
    <div role="dialog" aria-label="Keyboard Shortcuts" className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
      <div className="rounded-xl bg-white p-6 shadow-xl dark:bg-slate-900">
        <h3 className="font-semibold">Keyboard Shortcuts</h3>
        <ul className="mt-2 text-xs space-y-1">
          <li>Ctrl+K — Global Search</li>
          <li>Ctrl+Enter — Execute SQL</li>
        </ul>
        <button onClick={onClose} className="mt-4 rounded bg-brand-600 px-3 py-1 text-xs text-white">Close</button>
      </div>
    </div>
  );
}
