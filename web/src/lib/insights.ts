export type Persona = {
  name: string;
  age: number;
  interests: string;
  pain_points: string;
};

export type Swot = Record<string, string[]>;

export type Tagline = {
  tagline: string;
  explanation: string;
};

export type Insights = {
  personas: Persona[];
  swot: Swot;
  taglines: Tagline[];
};
