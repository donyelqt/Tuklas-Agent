import { architecture } from "@/lib/copy";

const IW = 19;
const BOX_W = IW + 2;

const CORRIDOR_W = 6;

const CHAIN_X = 0;
const SIDE_X = CHAIN_X + BOX_W + CORRIDOR_W;
const WIDTH = SIDE_X + BOX_W;

const centre = (x: number): number => x + 1 + (IW >> 1);

const CHAIN_C = centre(CHAIN_X);

const SLOT_H = 5;

type Role = "rule" | "name" | "layer" | "retry";

interface Seg {
  text: string;
  role: Role;
}

const ROLE_CLASS: Record<Role, string> = {
  rule: "text-ink-5",
  name: "text-ink-9",
  layer: "text-ink-7",
  retry: "text-accent",
};

type Cell = { ch: string; role: Role };

const blankRow = (): Cell[] =>
  Array.from({ length: WIDTH }, () => ({ ch: " ", role: "rule" as Role }));

class Grid {
  rows: Cell[][] = [];

  add(): Cell[] {
    const row = blankRow();
    this.rows.push(row);
    return row;
  }

  put(row: Cell[], x: number, ch: string, role: Role): void {
    if (x < 0 || x >= WIDTH) return;
    row[x] = { ch, role };
  }

  text(row: Cell[], x: number, text: string, role: Role): void {
    for (let i = 0; i < text.length; i++) {
      this.put(row, x + i, text[i], role);
    }
  }

  render(): Seg[][] {
    return this.rows.map((row) => {

      let last = -1;
      for (let i = row.length - 1; i >= 0; i--) {
        if (row[i]!.ch !== " ") {
          last = i;
          break;
        }
      }

      const segs: Seg[] = [];
      let cur: Seg | null = null;
      for (let i = 0; i <= last; i++) {
        const cell = row[i]!;
        if (cur && cur.role === cell.role) cur.text += cell.ch;
        else {
          cur = { text: cell.ch, role: cell.role };
          segs.push(cur);
        }
      }
      return segs;
    });
  }
}

function buildDrawing(): { segs: Seg[][] } {
  const { workflow, layerOf } = architecture;
  const { edges, branchLabel } = workflow;

  const flow = edges.filter((e) => e.kind === "flow");
  const retries = edges.filter((e) => e.kind === "retry");

  const chain: string[] = [];
  {
    const seen = new Set<string>();
    const start = flow.find((e) => !flow.some((o) => o.to === e.from))!.from;
    let cursor: string | undefined = start;
    while (cursor && !seen.has(cursor)) {
      seen.add(cursor);
      chain.push(cursor);
      cursor = flow.find((e) => e.from === cursor)?.to;
    }
  }

  const retryFrom = retries[0]!.from;
  const bridge = retries[0]!.to;
  const retryInto = retries[1]!.to;

  const pairAt = chain.indexOf(retryFrom) * SLOT_H;
  const intoTop = chain.indexOf(retryInto) * SLOT_H;

  const grid = new Grid();

  const ensure = (top: number): void => {
    while (grid.rows.length < top) grid.add();
  };

  const boxInto = (top: number, name: string, x: number): void => {
    ensure(top + 4);
    grid.text(grid.rows[top]!, x, "┌" + "─".repeat(IW) + "┐", "rule");

    const n = grid.rows[top + 1]!;
    grid.put(n, x, "│", "rule");
    grid.text(n, x + 1, name.padEnd(IW), "name");
    grid.put(n, x + BOX_W - 1, "│", "rule");

    const l = grid.rows[top + 2]!;
    grid.put(l, x, "│", "rule");
    grid.text(l, x + 1, (layerOf[name] ?? "").padEnd(IW), "layer");
    grid.put(l, x + BOX_W - 1, "│", "rule");

    grid.text(grid.rows[top + 3]!, x, "└" + "─".repeat(IW) + "┘", "rule");
  };

  for (let i = 0; i < chain.length; i++) {
    const name = chain[i]!;
    const top = i * SLOT_H;
    boxInto(top, name, CHAIN_X);
    ensure(top + (i < chain.length - 1 ? 5 : 4));
    if (i > 0) grid.put(grid.rows[top]!, CHAIN_C, "┬", "rule");
    if (i < chain.length - 1) {
      grid.put(grid.rows[top + 3]!, CHAIN_C, "┬", "rule");
      grid.put(grid.rows[top + 4]!, CHAIN_C, "▼", "rule");
    }
  }

  boxInto(pairAt, bridge, SIDE_X);

  {
    const row = grid.rows[pairAt + 1]!;
    grid.put(row, BOX_W - 1, "├", "retry");
    for (let x = BOX_W; x < SIDE_X; x++) {
      grid.put(row, x, "─", "retry");
    }
    grid.put(row, SIDE_X, "┤", "retry");

    grid.text(grid.rows[pairAt + 1]!, BOX_W, branchLabel, "retry");
  }

  {

    grid.put(grid.rows[pairAt]!, SIDE_X - 2, "─", "retry");

    const uprightTop = intoTop + 1;
    const uprightBottom = pairAt;

    for (let r = uprightTop; r <= uprightBottom; r++) {
      grid.put(grid.rows[r]!, SIDE_X - 1, "│", "retry");
    }
    grid.put(grid.rows[uprightBottom]!, SIDE_X - 1, "┬", "retry");

    grid.put(grid.rows[intoTop + 1]!, BOX_W - 1, "┤", "retry");
    for (let x = BOX_W; x < SIDE_X - 1; x++) {
      grid.put(grid.rows[intoTop + 1]!, x, "─", "retry");
    }
    grid.put(grid.rows[intoTop + 1]!, SIDE_X - 1, "└", "retry");

    const labelRow =
      uprightTop + Math.max(1, (uprightBottom - uprightTop) >> 1);
    grid.text(
      grid.rows[labelRow]!,
      SIDE_X - CORRIDOR_W,
      branchLabel,
      "retry",
    );
  }

  return { segs: grid.render() };
}

export function ArchitectureTerminalGraph(): React.JSX.Element {
  const { segs } = buildDrawing();

  return (
    <div className="overflow-x-auto">
      <pre
        data-testid="architecture-terminal-graph"
        data-variant="terminal-graph"
        aria-hidden="true"
        className="m-0 font-term text-[clamp(7px,1.9vw,13px)] leading-4"
      >
        {segs.map((row, i) => (
          <span key={i}>
            {row.map((seg, j) => (
              <span key={j} className={ROLE_CLASS[seg.role]}>
                {seg.text}
              </span>
            ))}
            {"\n"}
          </span>
        ))}
      </pre>
    </div>
  );
}
