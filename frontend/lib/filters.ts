export const TEAMS = ["CSK", "DC", "GT", "KKR", "LSG", "MI", "PBKS", "RR", "RCB", "SRH"];
export const TONES = ["all", "positive", "neutral", "negative"] as const;
export const LENSES = [
  { id: "scatter", label: "Buzz vs. Value" },
  { id: "liked", label: "Most liked" },
  { id: "replied", label: "Most replied" },
] as const;

export type Tone = (typeof TONES)[number];
export type Lens = (typeof LENSES)[number]["id"];

export interface Filters { team: string; tone: Tone; lens: Lens }

export function readFilters(params: URLSearchParams): Filters {
  const team = params.get("team") ?? "ALL";
  const tone = params.get("tone") as Tone;
  const lens = params.get("lens") as Lens;
  return {
    team: TEAMS.includes(team) ? team : "ALL",
    tone: TONES.includes(tone) ? tone : "all",
    lens: LENSES.some((l) => l.id === lens) ? lens : "scatter",
  };
}
