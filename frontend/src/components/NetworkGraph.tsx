import { useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import ForceGraph2D, { type ForceGraphMethods, type LinkObject, type NodeObject } from 'react-force-graph-2d';
import type { GraphLink, RiskLevel } from '../api/types';
import { useTheme } from '../context/theme';
import { formatEuro } from '../lib/format';
import { RISK_LEVELS } from '../lib/labels';

interface Account {
  id: string;
  nom: string;
  score_risque: number;
  niveau_risque: RiskLevel;
}
type Flow = { total_eur: number; nombre: number };
type Node = NodeObject<Account>;
type Link = LinkObject<Account, Flow>;

interface Props {
  nodes: Account[];
  links: GraphLink[];
  centers?: string[];
  removed?: string[]; // grisés, sans relayout
  added?: { source: string; cible: string }[];
  onSelect?: (id: string) => void;
}

// force-graph remplace les ids par les nœuds après le layout
const endId = (end: Link['source']) => String(typeof end === 'object' ? end.id : end);

export default function NetworkGraph({ nodes, links, centers = [], removed = [], added = [], onSelect }: Props) {
  const frame = useRef<HTMLDivElement>(null);
  const graph = useRef<ForceGraphMethods<Node, Link> | undefined>(undefined);
  const fitted = useRef<object | null>(null);
  const [width, setWidth] = useState(0);
  const [hover, setHover] = useState<string | null>(null);
  const [hovered, setHovered] = useState<string | null>(null);
  const { theme } = useTheme();
  const dark = theme === 'dark';
  const ink = dark ? '#e3ecee' : '#102428';
  const paper = dark ? '#112225' : '#ffffff';
  const edge = dark ? '#3c575e' : '#b4c3c8';
  const newLink = dark ? '#5cb3c7' : '#1c6c80';
  const mounted = width > 0;
  const idleHint = window.matchMedia('(hover: none)').matches
    ? 'Écartez deux doigts pour zoomer'
    : 'Survolez un élément, molette pour zoomer';

  useEffect(() => {
    const observer = new ResizeObserver(([entry]) => setWidth(Math.floor(entry.contentRect.width)));
    observer.observe(frame.current!);
    return () => observer.disconnect();
  }, []);

  // forces par défaut trop serrées sur les graphes denses
  useLayoutEffect(() => {
    graph.current?.d3Force('charge')?.strength(-140);
    graph.current?.d3Force('link')?.distance(45);
  }, [mounted]);

  // pas de relayout à la neutralisation
  const data = useMemo(
    () => ({
      nodes: nodes.map((n) => ({ ...n }) as Node),
      links: links.map((l) => ({ source: l.source, target: l.cible, total_eur: l.total_eur, nombre: l.nombre }) as Link),
    }),
    [nodes, links],
  );

  const maxTotal = Math.max(1, ...links.map((l) => l.total_eur));
  // taille min. à l'écran quand on dézoome
  const radius = (id: string, scale: number) => (centers.includes(id) ? Math.max(8, 7 / scale) : Math.max(5, 4 / scale));
  const isGone = (link: Link) => removed.includes(endId(link.source)) || removed.includes(endId(link.target));

  function drawNode(node: Node, ctx: CanvasRenderingContext2D, scale: number) {
    const { x = 0, y = 0 } = node;
    const r = radius(node.id, scale);
    ctx.globalAlpha = removed.includes(node.id) ? 0.15 : 1;
    ctx.beginPath();
    ctx.arc(x, y, r, 0, 2 * Math.PI);
    ctx.fillStyle = RISK_LEVELS[node.niveau_risque].color;
    ctx.fill();
    if (centers.includes(node.id)) {
      ctx.lineWidth = 3 / scale;
      ctx.strokeStyle = ink;
      ctx.stroke();
    }
    ctx.globalAlpha = 1;
  }

  // labels sans chevauchement, priorité : survol > centre > score
  function drawLabels(ctx: CanvasRenderingContext2D, scale: number) {
    const rank = (n: Node) =>
      n.id === hovered ? 3000 : centers.includes(n.id) ? 2000 : removed.includes(n.id) ? -1 : n.score_risque;
    const taken = data.nodes.map((n) => {
      const r = radius(n.id, scale);
      return { id: n.id, x0: (n.x ?? 0) - r, y0: (n.y ?? 0) - r, x1: (n.x ?? 0) + r, y1: (n.y ?? 0) + r };
    });
    ctx.font = "11px 'IBM Plex Mono', monospace";
    const widths = new Map(data.nodes.map((n) => [n.id, ctx.measureText(n.id).width / scale]));
    for (const node of [...data.nodes].sort((a, b) => rank(b) - rank(a))) {
      const { id, x = 0, y = 0 } = node;
      const top = y + radius(id, scale) + 3 / scale;
      const half = widths.get(id)! / 2;
      const box = { id, x0: x - half, y0: top, x1: x + half, y1: top + 12 / scale };
      const hidden = taken.some((t) => t.id !== id && box.x0 < t.x1 && box.x1 > t.x0 && box.y0 < t.y1 && box.y1 > t.y0);
      if (hidden && rank(node) < 2000) continue;
      taken.push(box);
      // dessiné en px écran, sinon flou au zoom
      ctx.save();
      ctx.translate(x, top);
      ctx.scale(1 / scale, 1 / scale);
      ctx.globalAlpha = removed.includes(id) ? 0.15 : 1;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'top';
      ctx.lineWidth = 3;
      ctx.lineJoin = 'round';
      ctx.strokeStyle = paper;
      ctx.strokeText(id, 0, 0);
      ctx.fillStyle = ink;
      ctx.fillText(id, 0, 0);
      ctx.restore();
    }
  }

  function drawAddedLinks(ctx: CanvasRenderingContext2D, scale: number) {
    const byId = new Map(data.nodes.map((n) => [n.id, n]));
    ctx.strokeStyle = ctx.fillStyle = newLink;
    ctx.lineWidth = 2.5 / scale;
    for (const { source, cible } of added) {
      const a = byId.get(source);
      const b = byId.get(cible);
      if (a?.x === undefined || a.y === undefined || b?.x === undefined || b.y === undefined) continue;
      const angle = Math.atan2(b.y - a.y, b.x - a.x);
      const tipX = b.x - Math.cos(angle) * radius(cible, scale);
      const tipY = b.y - Math.sin(angle) * radius(cible, scale);
      ctx.setLineDash([6 / scale, 4 / scale]);
      ctx.beginPath();
      ctx.moveTo(a.x, a.y);
      ctx.lineTo(tipX, tipY);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.beginPath();
      ctx.moveTo(tipX, tipY);
      ctx.lineTo(tipX - Math.cos(angle - 0.4) * (9 / scale), tipY - Math.sin(angle - 0.4) * (9 / scale));
      ctx.lineTo(tipX - Math.cos(angle + 0.4) * (9 / scale), tipY - Math.sin(angle + 0.4) * (9 / scale));
      ctx.fill();
    }
  }

  const height = width < 500 ? 340 : 460;

  return (
    <div>
      <div
        ref={frame}
        className="overflow-hidden rounded border border-line"
        role="img"
        aria-label={`Graphe de ${nodes.length} comptes et ${links.length} flux`}
      >
        {width > 0 && (
          <ForceGraph2D<Account, Flow>
            ref={graph}
            graphData={data}
            width={width}
            height={height}
            maxZoom={4}
            warmupTicks={150}
            cooldownTicks={0}
            onEngineStop={() => {
              if (fitted.current === data) return;
              fitted.current = data;
              graph.current?.zoomToFit(0, 30);
              // évite des nœuds énormes sur les petits graphes
              if ((graph.current?.zoom() ?? 0) > 2.2) graph.current?.zoom(2.2, 0);
            }}
            nodeLabel={() => ''}
            nodeRelSize={1}
            nodeVal={(n) => radius(n.id, 1) ** 2}
            nodeCanvasObject={drawNode}
            nodePointerAreaPaint={(node, color, ctx, scale) => {
              ctx.fillStyle = color;
              ctx.beginPath();
              ctx.arc(node.x ?? 0, node.y ?? 0, radius(node.id, scale) + 3 / scale, 0, 2 * Math.PI);
              ctx.fill();
            }}
            linkColor={(l) => (isGone(l) ? 'rgba(148,163,184,.15)' : edge)}
            linkWidth={(l) => 1 + 3 * Math.sqrt(l.total_eur / maxTotal)}
            linkDirectionalArrowLength={(l) => (isGone(l) ? 0 : 4)}
            linkDirectionalArrowRelPos={1}
            onRenderFramePost={(ctx, scale) => {
              drawAddedLinks(ctx, scale);
              drawLabels(ctx, scale);
            }}
            onNodeClick={(n) => onSelect?.(n.id)}
            onNodeHover={(n) => {
              setHovered(n?.id ?? null);
              setHover(n ? `${n.id}, ${n.nom} : score ${n.score_risque}` : null);
            }}
            onLinkHover={(l) =>
              setHover(l ? `${endId(l.source)} → ${endId(l.target)} : ${formatEuro(l.total_eur)} en ${l.nombre} virement(s)` : null)
            }
          />
        )}
      </div>
      <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-ink-2">
        {Object.values(RISK_LEVELS).map(({ label, color }) => (
          <span key={label} className="flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full" style={{ background: color }} />
            {label}
          </span>
        ))}
        <span className="min-h-4 text-muted">{hover ?? idleHint}</span>
      </div>
    </div>
  );
}
