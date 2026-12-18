import { FileText } from "lucide-react";

export default function SourceList({ sources = [] }) {
  if (!sources.length) {
    return <p className="text-sm text-slate-500">No policy chunks retrieved.</p>;
  }
  return (
    <ul className="space-y-2">
      {sources.map((source, index) => (
        <li key={index} className="rounded-lg border border-slate-200 bg-white p-3">
          <div className="flex items-center gap-2 text-sm font-medium text-slate-800">
            <FileText className="h-4 w-4 shrink-0 text-slate-400" />
            <span>{source.citation || `${source.title || source.source} - ${source.section}`}</span>
            {typeof source.similarity === "number" && (
              <span className="ml-auto shrink-0 text-xs font-normal text-slate-500">
                {(source.similarity * 100).toFixed(0)}% match
              </span>
            )}
          </div>
          {source.text && (
            <p className="mt-2 whitespace-pre-line text-xs leading-relaxed text-slate-600">{source.text}</p>
          )}
        </li>
      ))}
    </ul>
  );
}
