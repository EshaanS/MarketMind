import { NextResponse } from "next/server";

export async function POST(req: Request) {
  const { brand, product } = await req.json();

  const prompt = `You are a marketing strategist. Given the following brand and product, generate:
  1. Three distinct consumer personas (name, age, interests, pain points)
  2. A SWOT analysis (Strengths, Weaknesses, Opportunities, Threats)
  3. Three tagline suggestions with a one-sentence explanation each

  Brand: ${brand}
  Product: ${product}

  IMPORTANT FORMATTING RULES:
  - For personas: "interests" and "pain_points" should be plain text strings separated by commas and spaces, NOT bullet points or newlines
  - For SWOT: Each category (Strengths, Weaknesses, Opportunities, Threats) should be an array of strings
  - For taglines: Each should have "tagline" and "explanation" as strings
  - All text should have proper spacing between words

  Example format:
  {
    "personas": [
      {
        "name": "Sarah Chen",
        "age": 32,
        "interests": "Running marathons, Training hard, Fitness tracking",
        "pain_points": "Finding time to train, Injury prevention, Gear costs"
      }
    ],
    "swot": {
      "Strengths": ["Point one here", "Point two here"],
      "Weaknesses": ["Point one here"],
      "Opportunities": ["Point one here"],
      "Threats": ["Point one here"]
    },
    "taglines": [
      {
        "tagline": "Just Do It",
        "explanation": "This empowers people to take action."
      }
    ]
  }

  Respond in valid JSON only matching this exact structure.`;

  try {
    console.log("API Key exists:", !!process.env.GEMINI_API_KEY);

    const response = await fetch(
      `https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key=${process.env.GEMINI_API_KEY}`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          contents: [{
            parts: [{ text: prompt }]
          }]
        })
      }
    );

    const result = await response.json();

    if (!response.ok) {
      throw new Error(JSON.stringify(result));
    }

    const text = result.candidates[0].content.parts[0].text;
    const cleanText = text.replace(/```json\n?|\n?```/g, '').trim();
    const data = JSON.parse(cleanText);

    return NextResponse.json(data);
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error);
    console.error("Full error:", error);
    console.error("Error message:", message);
    return NextResponse.json({ error: "Generation failed", details: message }, { status: 500 });
  }
}