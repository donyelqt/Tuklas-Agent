

export interface DocumentSummary {
  id: string;
  name: string;
  page_count: number;
  created_at: string;
}

export interface Pagination {
  page: number;
  page_size: number;
  total_items: number;
  total_pages: number;
}

export interface DocumentList {
  data: DocumentSummary[];
  pagination: Pagination;
}

export interface TreeNode {
  id: string;
  type: string;
  title: string;
  depth: number;
  position: number;
  page_start: number | null;
  page_end: number | null;
  child_count: number;
  children: TreeNode[];
}

export interface TreeResponse {
  root: TreeNode;
  children: TreeNode[];
}

export interface NodeSource {
  node_id: string;
  text: string;
  page_start: number | null;
  page_end: number | null;
  hierarchy_path: string[];
}

export interface Citation {
  n: number;
  node_id: string;
  label: string;
  page_start: number | null;
  page_end: number | null;
}

export interface AskResponse {
  answer_markdown: string;
  citations: Citation[];
  evidence_ids: string[];
  iterations: number;
  latency_ms: number;
  tokens: { in: number; out: number };
  tokens_source?: "estimated" | "provider";
  insufficient: boolean;
}

export interface ErrorBody {
  error: {
    code: string;
    message: string;
    details: Record<string, unknown>;
  };
}

export type Step =
  | { kind: "plan"; subQuestions: string[] }
  | { kind: "tool_call"; tool: string; args: Record<string, unknown> }
  | { kind: "tool_result"; tool: string; resultIds: string[]; relevant: boolean }
  | { kind: "evidence"; evidenceIds: string[]; insufficient: boolean };
