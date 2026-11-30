import type { Tagline } from "@/lib/insights";

export default function TaglineList({ taglines }: { taglines: Tagline[] }) {
  return (
    <div>
      <h2 className="text-2xl font-bold text-gray-800 mb-4">Tagline Suggestions</h2>
      <div className="space-y-3">
        {taglines.map((t, i) => (
          <div key={i} className="bg-white rounded-xl shadow p-5 border border-gray-100 flex gap-4 items-start">
            <span className="bg-blue-600 text-white text-sm font-bold rounded-full w-7 h-7 flex items-center justify-center shrink-0">{i + 1}</span>
            <div>
              <p className="font-semibold text-gray-800">&ldquo;{t.tagline}&rdquo;</p>
              <p className="text-sm text-gray-500 mt-1">{t.explanation}</p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
