// Typed client for the Eagle Galaxies FastAPI backend (apps/api).

export const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000").replace(/\/$/, "");

export type Undertone = "cool" | "neutral" | "warm" | "olive";

export type Questionnaire = {
  vein_colour?: "blue" | "purple" | "green" | "mixed";
  jewellery?: "silver" | "gold" | "both";
  sun_reaction?: "burns" | "burns_then_tans" | "tans" | "rarely_burns";
  skin_looks_greyish?: "yes" | "no";
};

export type ShadeRecommendation = {
  rank: number;
  brand: string;
  product: string;
  shade_name: string;
  shade_code: string | null;
  undertone: Undertone;
  hex: string;
  delta_e: number;
  verified: boolean;
  /** measured: from the product; approximate: from retailer swatch photos; reference: not a real product. */
  colour_source?: "measured" | "approximate" | "reference";
  /** The brand's own shade description, e.g. "for light skin with warm yellow undertones". */
  description?: string | null;
};

export type AnalyseResult = {
  session_id: string;
  confidence: number;
  profile: {
    depth: string;
    depth_level: number;
    undertone: Undertone;
    image_undertone: Undertone;
    questionnaire_undertone: Undertone | null;
    agreement: boolean;
    /** False when lighting or a filter distorted the photo's colours. */
    photo_reliable?: boolean;
    ita: number;
    hue: number;
    chroma: number;
  };
  skin: { lab: number[]; hex: string };
  /** How the skin was measured; regions are [x0, y0, x1, y1] fractions of the photo. */
  sampling?: {
    method: "face" | "tap" | "centre";
    regions: number[][];
    /** Lighting tint that was found and corrected, if any. */
    cast?: { tint: string; strength: number; corrected: boolean; reference: string } | null;
  };
  recommendations: ShadeRecommendation[];
  /** Best shade if the photo's undertone reading is right rather than the quiz's. */
  alternative?: ShadeRecommendation | null;
  warnings: string[];
  summary: string;
};

export type ChatTurn = { role: "user" | "assistant"; content: string };

export class ApiError extends Error {
  constructor(message: string, public status: number) {
    super(message);
  }
}

async function parse<T>(res: Response): Promise<T> {
  if (res.ok) return res.json() as Promise<T>;
  let message = `Something went wrong (${res.status}). Please try again.`;
  try {
    const body = await res.json();
    if (typeof body.detail === "string") message = body.detail;
  } catch {
    // non-JSON error body; keep the generic message
  }
  throw new ApiError(message, res.status);
}

async function request(path: string, init: RequestInit): Promise<Response> {
  try {
    return await fetch(`${API_URL}${path}`, init);
  } catch {
    throw new ApiError("Can't reach the shade-matching server. Check your connection and try again.", 0);
  }
}

export async function analysePhoto(
  photo: File,
  quiz: Questionnaire,
  point: { x: number; y: number } | null,
): Promise<AnalyseResult> {
  const form = new FormData();
  form.append("image", photo);
  for (const [key, value] of Object.entries(quiz)) {
    if (value) form.append(key, value);
  }
  if (point) {
    form.append("sample_x", point.x.toFixed(4));
    form.append("sample_y", point.y.toFixed(4));
  }
  return parse<AnalyseResult>(await request("/analyse", { method: "POST", body: form }));
}

export async function askAssistant(sessionId: string, messages: ChatTurn[]): Promise<string> {
  const res = await request("/assistant/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId, messages }),
  });
  return (await parse<{ reply: string }>(res)).reply;
}

export async function deleteResults(sessionId: string): Promise<void> {
  const res = await request(`/results/${encodeURIComponent(sessionId)}`, { method: "DELETE" });
  // 404 means it is already gone (expired or deleted), which is what the user wanted.
  if (!res.ok && res.status !== 404) await parse<never>(res);
}
