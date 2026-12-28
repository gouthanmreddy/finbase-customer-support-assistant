export default function Message({ role, text, sources = [] }) {
  return (
    <div className={`message ${role}`}>
      <p>{text}</p>
      {sources.length > 0 && (
        <div className="sources">
          <strong>Sources</strong>
          {sources.map((s, i) => (
            <details key={i}>
              <summary>{s.source} (page {s.page})</summary>
              <pre>{s.text}</pre>
            </details>
          ))}
        </div>
      )}
    </div>
  );
}
