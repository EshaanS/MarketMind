"use client";
import { useState } from "react";
import PersonaCard from "@/components/PersonaCard";
import SwotGrid from "@/components/SwotGrid";
import TaglineList from "@/components/TaglineList";
import type { Insights } from "@/lib/insights";
import ApiStatus from "@/components/ApiStatus";

export default function Home() {
  const [brand, setBrand] = useState("");
  const [product, setProduct] = useState("");
  const [data, setData] = useState<Insights | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async () => {
    setLoading(true); setError(""); setData(null);
    try {
      const res = await fetch("/api/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ brand, product }),
      });
      if (!res.ok) throw new Error("Failed");
      setData(await res.json());
    } catch { setError("Something went wrong. Check your API key."); }
    finally { setLoading(false); }
  };

  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <h1 className="text-4xl font-bold text-center text-gray-800 mb-2">MarketMind</h1>
      <p className="text-center text-gray-500 mb-2">AI-Powered Consumer Insight Generator</p>
      <ApiStatus />

      <div className="max-w-2xl mx-auto bg-white rounded-xl shadow p-6 mb-8">
        <input className="w-full border rounded-lg p-3 mb-3 text-gray-700"
          placeholder="Brand name (e.g. Nike)" value={brand} onChange={e => setBrand(e.target.value)} />
        <input className="w-full border rounded-lg p-3 mb-4 text-gray-700"
          placeholder="Product (e.g. Running Shoes)" value={product} onChange={e => setProduct(e.target.value)} />
        <button onClick={handleSubmit} disabled={loading || !brand || !product}
          className="w-full bg-blue-600 text-white font-semibold py-3 rounded-lg disabled:opacity-40 hover:bg-blue-700 transition">
          {loading ? "Generating..." : "Generate Insights"}
        </button>
        {error && <p className="text-red-500 mt-3 text-sm">{error}</p>}
      </div>

      {data && (
        <div className="max-w-5xl mx-auto space-y-10">
          <PersonaCard personas={data.personas} />
          <SwotGrid swot={data.swot} />
          <TaglineList taglines={data.taglines} />
        </div>
      )}
    </div>
  );
}
