import type { Swot } from "@/lib/insights";

const colors: Record<string, string> = {
  Strengths: "bg-green-50 border-green-300 text-green-800",
  Weaknesses: "bg-red-50 border-red-300 text-red-800",
  Opportunities: "bg-blue-50 border-blue-300 text-blue-800",
  Threats: "bg-orange-50 border-orange-300 text-orange-800",
};

export default function SwotGrid({ swot }: { swot: Swot }) {
  return (
    <div>
      <h2 className="text-2xl font-bold text-gray-800 mb-4">SWOT Analysis</h2>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {Object.entries(swot).map(([key, items]) => (
          <div key={key} className={`rounded-xl border p-5 ${colors[key]}`}>
            <h3 className="text-lg font-bold mb-2">{key}</h3>
            <ul className="list-disc list-inside space-y-1 text-sm">
              {items.map((item, i) => <li key={i}>{item}</li>)}
            </ul>
          </div>
        ))}
      </div>
    </div>
  );
}
