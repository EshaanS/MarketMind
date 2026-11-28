import type { Persona } from "@/lib/insights";

export default function PersonaCard({ personas }: { personas: Persona[] }) {
  return (
    <div>
      <h2 className="text-2xl font-bold text-gray-800 mb-4">Consumer Personas</h2>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {personas.map((p, i) => (
          <div key={i} className="bg-white rounded-xl shadow p-5 border border-gray-100">
            <h3 className="text-lg font-semibold text-blue-600">{p.name}</h3>
            <p className="text-sm text-gray-400 mb-2">Age {p.age}</p>
            <p className="text-sm text-gray-600"><span className="font-medium">Interests:</span> {p.interests}</p>
            <p className="text-sm text-gray-600 mt-1"><span className="font-medium">Pain Points:</span> {p.pain_points}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
