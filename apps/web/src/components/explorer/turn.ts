import type { AskResponse, Step } from "./types";

export interface AskTurn {

  id: number;
  documentId: string;
  question: string;

  steps: Step[];

  tokenText: string;
  response: AskResponse | null;
  status: "asking" | "done" | "error";

  error: string | null;
}
