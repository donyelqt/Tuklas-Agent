import { architecture } from "@/lib/copy";

const NODE_W = 16.8;
const NODE_H_DESCRIBED = 21;

const NODE_H_COMPACT = 9;
const RETRY_EXTRA_H = 6;

const ROW = [
  { x: 2, y: 1 },
  { x: 21.6, y: 1 },
  { x: 40.8, y: 1 },
  { x: 60.4, y: 1 },
  { x: 79.6, y: 1 },
  { x: 80.4, y: 40 },
  { x: 2, y: 40 },
  { x: 80.4, y: 78 },
  { x: 60.8, y: 78 },
];

const ROW_COMPACT = [
  { x: 2, y: 5 },
  { x: 21.6, y: 5 },
  { x: 40.8, y: 5 },
  { x: 60.4, y: 5 },
  { x: 79.6, y: 5 },
  { x: 80.4, y: 43 },
  { x: 2, y: 43 },
  { x: 80.4, y: 81 },
  { x: 60.8, y: 81 },
];

const heightFor = (i: number, compact: boolean): number => {
  const step = architecture.workflow.steps[i];
  const base = compact ? NODE_H_COMPACT : NODE_H_DESCRIBED;

  const extra = !compact && step?.branch === true ? RETRY_EXTRA_H : 0;
  return base + extra;
};

interface Bounds {
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  cx: number;
  cy: number;
}

const nodeBounds = (
  i: number,
  rows: { x: number; y: number }[],
  canvasH: number,
  compact: boolean
): Bounds => {
  const p = rows[i]!;
  const h = heightFor(i, compact);
  const x1 = p.x * 10;
  const y1 = (p.y / 100) * canvasH;
  const boxH = (h / 100) * canvasH;
  return {
    x1,
    y1,
    x2: x1 + NODE_W * 10,
    y2: y1 + boxH,
    cx: x1 + NODE_W * 5,
    cy: y1 + boxH * 0.5,
  };
};

function edgeD(from: number, to: number, rows: typeof ROW, canvasH: number, compact: boolean): string {
  const a = nodeBounds(from, rows, canvasH, compact);
  const b = nodeBounds(to, rows, canvasH, compact);
  const sameRow = Math.abs(a.cy - b.cy) < 1;
  const sameCol = Math.abs(a.cx - b.cx) < 1;

  if (sameRow) {
    return b.cx > a.cx
      ? `M${a.x2} ${a.cy} H${b.x1}`
      : `M${a.x1} ${a.cy} H${b.x2}`;
  }
  if (sameCol) {
    return b.cy > a.cy
      ? `M${a.cx} ${a.y2} V${b.y1}`
      : `M${a.cx} ${a.y1} V${b.y2}`;
  }
  // Cross-row, cross-column: L-shaped via a midpoint on the source side.
  const midY = (a.cy + b.cy) / 2;
  return b.cy > a.cy
    ? `M${a.cx} ${a.y2} V${midY} H${b.cx} V${b.y1}`
    : `M${a.cx} ${a.y1} V${midY} H${b.cx} V${b.y2}`;
}

/*
 * Both renders are stacked in the same cell. The hidden one is never removed,
 * only faded and nudged 1px down, so the swap reads as a crossfade rather
 * than a pop, and the container never collapses between states. The 150ms
 * base is DESIGN.md section 6's base transition; the reduced-motion block
 * shortens it for readers who ask.
 */
const DETAIL_CSS = `
  [data-node-detail-panels] { display: grid; }
  [data-node-detail-panels] > * { grid-area: 1 / 1; }
  [data-node-detail="off"] {
    opacity: 0;
    transform: translateY(1px);
    transition: opacity 150ms cubic-bezier(0.4, 0, 0.2, 1),
      transform 150ms cubic-bezier(0.4, 0, 0.2, 1);
    pointer-events: none;
  }
  #node-detail-off:checked ~ [data-node-detail-panels] > [data-node-detail="on"] {
    opacity: 0;
    transform: translateY(1px);
    pointer-events: none;
  }
  #node-detail-off:checked ~ [data-node-detail-panels] > [data-node-detail="off"] {
    opacity: 1;
    transform: translateY(0);
  }
  [data-node-detail="on"] {
    opacity: 1;
    transform: translateY(0);
    transition: opacity 150ms cubic-bezier(0.4, 0, 0.2, 1),
      transform 150ms cubic-bezier(0.4, 0, 0.2, 1);
  }
  #node-detail-on:checked ~ [role="radiogroup"] label[for="node-detail-on"],
  #node-detail-off:checked ~ [role="radiogroup"] label[for="node-detail-off"] {
    color: var(--color-ink-7);
    border-bottom-color: var(--color-accent);
  }
`;

/* One node box. `compact` drops the body row and draws the shorter box, so the
 * name-only layout reads as nine chips rather than nine boxes with holes. */
function NodeBoxes({
  steps,
  layerOf,
  compact,
}: {
  steps: typeof architecture.workflow.steps;
  layerOf: Record<string, string>;
  compact: boolean;
}): React.JSX.Element {
  return (
    <>
      {steps.map((step, i) => {
        const p = (compact ? ROW_COMPACT : ROW)[i]!;
        const layerId = layerOf[step.name] ?? "";
        const isRetry = step.branch === true;
        return (
          <div
            key={step.name}
            className={`absolute bg-ink-2 px-2 ${
              compact ? "py-1" : "py-1.5"
            } ${isRetry ? "border border-accent" : "border border-ink-4"}`}
            style={{
              left: `${p.x}%`,
              top: `${p.y}%`,
              width: `${NODE_W}%`,
              height: `${heightFor(i, compact)}%`,
            }}
          >
            <div className="flex items-baseline justify-between gap-1">
              <div
                className={`font-mono text-[9px] leading-none ${
                  isRetry ? "text-accent" : "text-ink-7"
                }`}
              >
                {String(i + 1).padStart(2, "0")}
              </div>
              {isRetry ? (
                <div className="font-mono text-[8px] uppercase tracking-[0.12em] leading-none text-accent">
                  RETRY
                </div>
              ) : null}
            </div>
            <div
              className={`font-mono text-[10px] leading-tight ${
                isRetry ? "text-accent" : "text-ink-9"
              }`}
            >
              {step.name}
            </div>
            <div className="font-mono text-[9px] leading-tight text-ink-7">
              {layerId}
            </div>
            {compact ? null : (
              <div
                className={`mt-1 text-[9px] leading-[1.3] text-ink-7 ${
                  isRetry ? "line-clamp-6" : "line-clamp-4"
                }`}
              >
                {step.body}
              </div>
            )}
          </div>
        );
      })}
    </>
  );
}

function Edges({
  compact,
  canvasH,
}: {
  compact: boolean;
  canvasH: number;
}): React.JSX.Element {
  const steps = architecture.workflow.steps;
  const edges = architecture.workflow.edges;
  const rows = compact ? ROW_COMPACT : ROW;
  return (
    <>
      <defs>
        <marker
          id="node-graph-arrow"
          viewBox="0 0 10 10"
          refX="9"
          refY="5"
          markerWidth="9"
          markerHeight="9"
          orient="auto"
          markerUnits="userSpaceOnUse"
        >
          <path d="M0 0 L10 5 L0 10 Z" fill="var(--color-ink-4)" />
        </marker>
        <marker
          id="node-graph-arrow-retry"
          viewBox="0 0 10 10"
          refX="9"
          refY="5"
          markerWidth="9"
          markerHeight="9"
          orient="auto"
          markerUnits="userSpaceOnUse"
        >
          <path d="M0 0 L10 5 L0 10 Z" fill="var(--color-accent)" />
        </marker>
      </defs>
      {edges.map((edge) => {
        const fi = steps.findIndex((s) => s.name === edge.from);
        const ti = steps.findIndex((s) => s.name === edge.to);
        const isRetry = edge.kind === "retry";
        return (
          <path
            key={`${edge.from}-${edge.to}`}
            d={edgeD(fi, ti, rows, canvasH, compact)}
            fill="none"
            stroke={isRetry ? "var(--color-accent)" : "var(--color-ink-4)"}
            strokeWidth="1.5"
            vectorEffect="non-scaling-stroke"
            markerEnd={isRetry ? "url(#node-graph-arrow-retry)" : "url(#node-graph-arrow)"}
          />
        );
      })}
    </>
  );
}

export function ArchitectureNodeGraph(): React.JSX.Element {
  const steps = architecture.workflow.steps;
  const layerOf = architecture.layerOf;
  const nodeDetail = architecture.nodeDetail;

  return (
    <div
      data-testid="architecture-node-graph"
      data-variant="node-graph"
      className="overflow-x-hidden"
    >
      <div data-node-detail-view className="relative isolate flex flex-col">
        <style dangerouslySetInnerHTML={{ __html: DETAIL_CSS }} />

        {/* The control. Hidden radios come first as siblings of both the
            labels and the graph, so the CSS above can reach either. */}
        <input
          type="radio"
          id="node-detail-on"
          name="node-detail"
          value="on"
          aria-label={nodeDetail.on}
          defaultChecked
          className="sr-only"
        />
        <input
          type="radio"
          id="node-detail-off"
          name="node-detail"
          value="off"
          aria-label={nodeDetail.off}
          className="sr-only"
        />
        <div
          aria-label={nodeDetail.caption}
          role="radiogroup"
          tabIndex={-1}
          className="mb-3 inline-flex items-center gap-3 self-start"
        >
          <label
            htmlFor="node-detail-on"
            data-testid="node-detail-label-on"
            className="cursor-pointer border-b-2 border-transparent px-1 py-1 font-mono text-[10px] uppercase tracking-[0.14em] text-ink-9 transition-colors duration-150 hover:text-ink-7"
          >
            {nodeDetail.on}
          </label>
          <label
            htmlFor="node-detail-off"
            data-testid="node-detail-label-off"
            className="cursor-pointer border-b-2 border-transparent px-1 py-1 font-mono text-[10px] uppercase tracking-[0.14em] text-ink-9 transition-colors duration-150 hover:text-ink-7"
          >
            {nodeDetail.off}
          </label>
        </div>

        <div data-node-detail-panels className="overflow-x-auto">
          <div data-node-detail="on" className="relative h-full">
            <div className="relative" style={{ aspectRatio: "1000/600" }}>
              <svg
                viewBox="0 0 1000 600"
                preserveAspectRatio="xMidYMid meet"
                aria-hidden="true"
                className="absolute inset-0 h-full w-full"
              >
                <Edges compact={false} canvasH={600} />
              </svg>
              <NodeBoxes steps={steps} layerOf={layerOf} compact={false} />
            </div>
          </div>

          <div data-node-detail="off" className="relative h-full">
            {/* The compact canvas keeps the described one's proportions, so a
                compact box is the height the pre-description node graph drew
                rather than a shrunken copy of the described box. */}
            <div className="relative" style={{ aspectRatio: "1000/600" }}>
              <svg
                viewBox="0 0 1000 600"
                preserveAspectRatio="xMidYMid meet"
                aria-hidden="true"
                className="absolute inset-0 h-full w-full"
              >
                <Edges compact canvasH={600} />
              </svg>
              <NodeBoxes steps={steps} layerOf={layerOf} compact />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
