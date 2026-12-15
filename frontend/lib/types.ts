export type Quadrant =
  | "consensus_star" | "overhyped" | "hidden_gem" | "low_priority" | "low_signal" | "unsold";

export interface Player {
  player_id: string;
  name: string;
  team_code: string;
  // "In auction" (no result yet), "Sold" or "Unsold"
  status: string;
  base_price: number | null;
  sold_price: number | null;
  buzz_score: number;
  value_approval_pct: number | null;
  value_comments: number;
  mention_count: number;
  quadrant: Quadrant;
}

export interface Comment {
  comment_id: string;
  video_id: string;
  text: string;
  tone: "Positive" | "Neutral" | "Negative";
  value_tag: "WORTH_IT" | "OVERHYPED" | "NONE";
  like_count: number;
  reply_count: number;
  timestamp: string;
  players: string[];
}

export interface Point {
  timestamp: string;
  auction_milestone: string;
  positive_pct: number;
  neutral_pct: number;
  negative_pct: number;
  comment_volume: number;
}

export interface Card { count: number; top: string[] }

export interface Dashboard {
  updated_at: string | null;
  comment_count: number;
  kpis: { buzzing: Card; worth_it: Card; bargains: Card; overhyped: Card } | null;
  players: Player[];
  timeline: Point[];
  top_liked: Comment[];
  top_replied: Comment[];
}

export interface Squads {
  franchises: {
    team_code: string;
    name: string;
    total_purse: number;
    remaining_purse: number;
    slots_left: number;
    retained_count: number;
    as_of: string;
  }[];
  players: {
    player_id: string; name: string; team_code: string; status: string; squad_price: number | null;
  }[];
}
