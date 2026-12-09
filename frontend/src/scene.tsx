import React, { useEffect, useMemo, useRef } from 'react';

/* ============================================================
   مشهد المكتب (isometric) — SVG خالص بدون أي مكتبات خارجية.
   كل الأبعاد مشتقة من s (تباعد الشبكة) حتى يتدرّج المشهد
   مع عرض الشاشة بدون أي تشويه أو تكسير.
   ============================================================ */

const ISO = Math.sqrt(3) / 2;
type P = [number, number];

const project = (x: number, y: number, z: number): P => [(x - y) * ISO, (x + y) / 2 - z];
const poly = (points: P[]) => points.map((p) => `${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(' ');

export type SceneStatus = 'working' | 'idle' | 'waiting' | 'failed';

export type SceneDesk = {
  id: string;
  short: string;
  status: SceneStatus;
  accent: string;
  manager?: boolean;
  plant?: boolean;
};

/* تسليم بين مكتبين: المكتب اللي طالب، المكتب اللي بيتعامل معاه، والحاجة المتنقلة */
export type SceneHandoff = { id: string; from: string; to: string; what: string };
export type HandoffPhase = 'walk' | 'stand' | 'back';
export type ActiveHandoff = { index: number; phase: HandoffPhase; startedAt: number } | null;

/* لازم يطابق توقيت المشي اللي في App */
const WALK_MS = 2600;

type Cfg = {
  s: number;
  wallH: number;
  plate: number;
  pill: number;
  badge: number;
  vb: string;
  showLabels: boolean;
  showPill: boolean;
  showDetail: boolean;
};

const WIDE: Cfg = {
  s: 170,
  wallH: 196,
  plate: 17,
  pill: 13.6,
  badge: 0,
  vb: '-505 -230 1010 805',
  showLabels: true,
  showPill: true,
  showDetail: true,
};

const PHONE: Cfg = {
  s: 132,
  wallH: 132,
  plate: 0,
  pill: 0,
  badge: 25,
  vb: '-380 -140 760 610',
  showLabels: false,
  showPill: false,
  showDetail: false,
};

const STATUS_LABEL: Record<SceneStatus, string> = {
  working: 'قيد العمل',
  idle: 'جاهز',
  waiting: 'بانتظار ردك',
  failed: 'فيه تعطّل',
};

type BoxProps = {
  x: number;
  y: number;
  z: number;
  w: number;
  d: number;
  h: number;
  top: string;
  right: string;
  left: string;
};

function IsoBox({ x, y, z, w, d, h, top, right, left }: BoxProps) {
  const A = project(x, y, z + h);
  const B = project(x + w, y, z + h);
  const C = project(x + w, y + d, z + h);
  const D = project(x, y + d, z + h);
  const B0 = project(x + w, y, z);
  const C0 = project(x + w, y + d, z);
  const D0 = project(x, y + d, z);
  return (
    <g>
      <polygon points={poly([A, B, C, D])} fill={top} />
      <polygon points={poly([B, C, C0, B0])} fill={right} />
      <polygon points={poly([D, C, C0, D0])} fill={left} />
    </g>
  );
}

const C = {
  deskTop: '#2b5c9d',
  deskRight: '#1e4374',
  deskLeft: '#142d54',
  baseTop: '#1a3560',
  baseRight: '#142a4d',
  baseLeft: '#0f2038',
  chairTop: '#22375f',
  chairRight: '#182948',
  chairLeft: '#111f38',
  potTop: '#2b4269',
  potRight: '#1f3050',
  potLeft: '#17253f',
};

type DeskGeom = { dw: number; dd: number; deskH: number; x0: number; y0: number };

function geom(cfg: Cfg, desk: SceneDesk, cx: number, cy: number): DeskGeom {
  const s = cfg.s;
  const dw = (desk.manager ? 0.66 : 0.5) * s;
  const dd = (desk.manager ? 0.38 : 0.28) * s;
  const deskH = (desk.manager ? 0.2 : 0.18) * s;
  return { dw, dd, deskH, x0: cx - dw / 2, y0: cy - dd / 2 };
}

type Person = { shirt: string; skin: string; hair: string };

const PEOPLE: Person[] = [
  { shirt: '#3f6ea8', skin: '#d9a78b', hair: '#1c2436' },
  { shirt: '#2f7f8c', skin: '#c98d6b', hair: '#241a15' },
  { shirt: '#6b5aa0', skin: '#e3b393', hair: '#2c2233' },
  { shirt: '#4a5f8c', skin: '#a9714f', hair: '#161b26' },
  { shirt: '#3c7a6a', skin: '#d9a78b', hair: '#1f2733' },
  { shirt: '#5a5f96', skin: '#c98d6b', hair: '#231a2b' },
  { shirt: '#2f6f9c', skin: '#e3b393', hair: '#1b2331' },
  { shirt: '#7a5a92', skin: '#a9714f', hair: '#1a1620' },
  { shirt: '#456a95', skin: '#d9a78b', hair: '#20262f' },
];

function shade(hex: string, amount: number) {
  const n = parseInt(hex.slice(1), 16);
  const ch = (v: number) => Math.max(0, Math.min(255, Math.round(v * (1 + amount))));
  return `rgb(${ch((n >> 16) & 255)}, ${ch((n >> 8) & 255)}, ${ch(n & 255)})`;
}

/* شخصية قاعدة على الكرسي: تورس ورأس وشعر ودراعين بيتحركوا حسب الحالة */
function SeatedFigure({ s, cx, cy, person, state }: { s: number; cx: number; cy: number; person: Person; state: SceneStatus }) {
  const o = project(cx, cy, 0);
  const u = (n: number) => n * s;
  const zb = 0.1 * s; // سطح الكرسي
  const skinR = shade(person.skin, -0.12);
  const skinL = shade(person.skin, -0.24);

  return (
    <g transform={`translate(${o[0].toFixed(1)} ${o[1].toFixed(1)})`} className="hq-person">
      <g className="hq-figure" data-state={state}>
        {/* رجلين قاعدين */}
        <IsoBox x={u(-0.062)} y={u(-0.02)} z={zb} w={u(0.124)} d={u(0.1)} h={u(0.045)} top="#243049" right="#1b2539" left="#151d2c" />
        {/* الجسم */}
        <IsoBox
          x={u(-0.07)}
          y={u(-0.05)}
          z={zb + u(0.045)}
          w={u(0.14)}
          d={u(0.1)}
          h={u(0.13)}
          top={person.shirt}
          right={shade(person.shirt, -0.2)}
          left={shade(person.shirt, -0.34)}
        />
        {/* الرأس */}
        <IsoBox x={u(-0.042)} y={u(-0.038)} z={zb + u(0.175)} w={u(0.086)} d={u(0.078)} h={u(0.064)} top={person.skin} right={skinR} left={skinL} />
        {/* الشعر */}
        <IsoBox
          x={u(-0.045)}
          y={u(-0.041)}
          z={zb + u(0.239)}
          w={u(0.092)}
          d={u(0.084)}
          h={u(0.034)}
          top={person.hair}
          right={shade(person.hair, 0.1)}
          left={shade(person.hair, -0.2)}
        />
        {/* الدراعين — بيتحركوا مع الكتابة */}
        <g className="hq-arm hq-arm-a">
          <IsoBox x={u(-0.096)} y={u(-0.072)} z={zb + u(0.07)} w={u(0.028)} d={u(0.05)} h={u(0.085)} top={person.shirt} right={shade(person.shirt, -0.2)} left={shade(person.shirt, -0.34)} />
        </g>
        <g className="hq-arm hq-arm-b">
          <IsoBox x={u(0.068)} y={u(-0.072)} z={zb + u(0.07)} w={u(0.028)} d={u(0.05)} h={u(0.085)} top={person.shirt} right={shade(person.shirt, -0.2)} left={shade(person.shirt, -0.34)} />
        </g>
      </g>
    </g>
  );
}

/* مسار مشي بين مكتبين في الممرات: مش بيقطع أي مكتب */
function buildRoute(spots: { cx: number; cy: number }[], desks: SceneDesk[], s: number, fromIdx: number, toIdx: number) {
  const a = spots[fromIdx];
  const b = spots[toIdx];
  const chairA: [number, number] = [a.cx, a.cy + (desks[fromIdx].manager ? 0.26 : 0.21) * s];
  const dir = b.cx === a.cx ? 1 : Math.sign(b.cx - a.cx);
  const aisleX = a.cx + dir * 0.5 * s;
  const rowA = a.cy + 0.5 * s;
  const rowB = b.cy + 0.5 * s;
  const sideX = b.cx + 0.42 * s;
  const stand: [number, number] = [sideX, b.cy + 0.06 * s];

  const iso: [number, number][] = [chairA, [a.cx, rowA], [aisleX, rowA], [aisleX, rowB], [sideX, rowB], stand];
  const pts = iso.map(([x, y]) => project(x, y, 0));
  const cum: number[] = [0];
  for (let i = 1; i < pts.length; i++) {
    cum.push(cum[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  }
  return { pts, cum, total: cum[cum.length - 1] };
}

function pointAt(route: { pts: P[]; cum: number[]; total: number }, t: number): P {
  const target = Math.max(0, Math.min(1, t)) * route.total;
  let i = 1;
  while (i < route.cum.length - 1 && route.cum[i] < target) i++;
  const seg = route.cum[i] - route.cum[i - 1] || 1;
  const k = (target - route.cum[i - 1]) / seg;
  const p0 = route.pts[i - 1];
  const p1 = route.pts[i];
  return [p0[0] + (p1[0] - p0[0]) * k, p0[1] + (p1[1] - p0[1]) * k];
}

/* موظف واقف بيمشي: نفس أسلوب الشخصية القاعدة، بس واقف وعلى رجليه */
function Envoy({ s, person, walking, standing }: { s: number; person: Person; walking: boolean; standing: boolean }) {
  const u = (n: number) => n * s;
  const trousers = { top: '#2b3a56', right: '#212d44', left: '#192335' };
  const shirtR = shade(person.shirt, -0.2);
  const shirtL = shade(person.shirt, -0.34);

  return (
    <g className={`hq-envoy${walking ? ' is-walking' : ''}${standing ? ' is-standing' : ''}`}>
      <ellipse cx={0} cy={u(0.01)} rx={u(0.085)} ry={u(0.04)} fill="#02060f" opacity={0.4} />
      <g className="hq-envoy-body">
        <g className="hq-leg hq-leg-a">
          <IsoBox x={u(-0.036)} y={u(-0.018)} z={0} w={u(0.03)} d={u(0.034)} h={u(0.16)} {...trousers} />
        </g>
        <g className="hq-leg hq-leg-b">
          <IsoBox x={u(0.006)} y={u(-0.018)} z={0} w={u(0.03)} d={u(0.034)} h={u(0.16)} {...trousers} />
        </g>
        <IsoBox x={u(-0.058)} y={u(-0.042)} z={u(0.15)} w={u(0.116)} d={u(0.082)} h={u(0.15)} top={person.shirt} right={shirtR} left={shirtL} />
        <IsoBox x={u(-0.034)} y={u(-0.03)} z={u(0.29)} w={u(0.07)} d={u(0.064)} h={u(0.062)} top={person.skin} right={shade(person.skin, -0.12)} left={shade(person.skin, -0.24)} />
        <IsoBox x={u(-0.037)} y={u(-0.033)} z={u(0.352)} w={u(0.076)} d={u(0.07)} h={u(0.03)} top={person.hair} right={shade(person.hair, 0.1)} left={shade(person.hair, -0.2)} />
        {/* الدراعين — بيتبادلوا مع الخطوة، عكس الرجلين */}
        <g className="hq-envoy-arm hq-envoy-arm-a">
          <IsoBox x={u(-0.082)} y={u(-0.035)} z={u(0.18)} w={u(0.026)} d={u(0.032)} h={u(0.1)} top={person.shirt} right={shirtR} left={shirtL} />
        </g>
        <g className="hq-envoy-arm hq-envoy-arm-b">
          <IsoBox x={u(0.056)} y={u(-0.035)} z={u(0.18)} w={u(0.026)} d={u(0.032)} h={u(0.1)} top={person.shirt} right={shirtR} left={shirtL} />
        </g>
        {/* ملف ماسك في إيده */}
        <IsoBox x={u(0.052)} y={u(-0.092)} z={u(0.16)} w={u(0.05)} d={u(0.042)} h={u(0.045)} top="#7de9f5" right="#4bb9cc" left="#3a97a8" />
        {standing && (
          <g className="hq-take">
            <rect x={u(-0.105)} y={u(-0.5)} width={u(0.21)} height={u(0.105)} rx={u(0.05)} fill="#0e1c38" stroke="#3ee0f0" strokeWidth={1.2} />
            <circle cx={u(-0.05)} cy={u(-0.448)} r={u(0.012)} fill="#3ee0f0" />
            <circle cx={0} cy={u(-0.448)} r={u(0.012)} fill="#3ee0f0" />
            <circle cx={u(0.05)} cy={u(-0.448)} r={u(0.012)} fill="#3ee0f0" />
            <path d={`M ${u(-0.024)} ${u(-0.395)} L ${u(0)} ${u(-0.355)} L ${u(0.024)} ${u(-0.395)} Z`} fill="#0e1c38" stroke="#3ee0f0" strokeWidth={1.2} strokeLinejoin="round" />
          </g>
        )}
      </g>
    </g>
  );
}

function DeskBody({ cfg, desk, cx, cy, selected, person, hidePerson, receiving }: { cfg: Cfg; desk: SceneDesk; cx: number; cy: number; selected: boolean; person: Person; hidePerson?: boolean; receiving?: boolean }) {
  const s = cfg.s;
  const { dw, dd, deskH, x0, y0 } = geom(cfg, desk, cx, cy);

  const monW = dw * 0.5;
  const monH = deskH * 0.95;
  const mx = cx - monW / 2;
  const my = y0 + dd * 0.1;
  const mz = deskH;

  const front = project(x0 + 0.015 * s, y0 + dd, deskH + 0.045 * s);
  const front2 = project(x0 + dw - 0.015 * s, y0 + dd, deskH + 0.045 * s);
  const base = project(cx, cy, 0);

  return (
    <g>
      <ellipse cx={base[0]} cy={base[1] + 0.04 * s} rx={0.4 * s} ry={0.21 * s} fill="url(#hq-shadow)" />
      {desk.status === 'working' && (
        <ellipse cx={base[0]} cy={base[1]} rx={0.3 * s} ry={0.16 * s} fill={desk.accent} opacity={0.07} />
      )}

      {receiving && (
        <polygon
          className="hq-recv"
          points={poly([
            project(x0 - 0.07 * s, y0 - 0.07 * s, 0.6),
            project(x0 + dw + 0.07 * s, y0 - 0.07 * s, 0.6),
            project(x0 + dw + 0.07 * s, y0 + dd + 0.07 * s, 0.6),
            project(x0 - 0.07 * s, y0 + dd + 0.07 * s, 0.6),
          ])}
          fill={desk.accent}
          fillOpacity={0.18}
          stroke={desk.accent}
          strokeWidth={0.022 * s}
        />
      )}

      {selected && (
        <polygon
          className="hq-ring"
          points={poly([
            project(x0 - 0.07 * s, y0 - 0.07 * s, 0.6),
            project(x0 + dw + 0.07 * s, y0 - 0.07 * s, 0.6),
            project(x0 + dw + 0.07 * s, y0 + dd + 0.07 * s, 0.6),
            project(x0 - 0.07 * s, y0 + dd + 0.07 * s, 0.6),
          ])}
          fill={desk.accent}
          fillOpacity={0.12}
          stroke={desk.accent}
          strokeWidth={0.014 * s}
        />
      )}

      <IsoBox
        x={x0 + 0.055 * s}
        y={y0 + 0.045 * s}
        z={0}
        w={dw - 0.11 * s}
        d={dd - 0.09 * s}
        h={deskH - 0.04 * s}
        top={C.baseTop}
        right={C.baseRight}
        left={C.baseLeft}
      />

      <IsoBox
        x={x0}
        y={y0}
        z={deskH - 0.04 * s}
        w={dw}
        d={dd}
        h={0.045 * s}
        top={C.deskTop}
        right={C.deskRight}
        left={C.deskLeft}
      />
      <polygon
        points={poly([
          project(x0, y0, deskH + 0.006 * s),
          project(x0 + dw, y0, deskH + 0.006 * s),
          project(x0 + dw, y0 + dd, deskH + 0.006 * s),
          project(x0, y0 + dd, deskH + 0.006 * s),
        ])}
        fill="none"
        stroke="#7fb3ef"
        strokeOpacity={0.28}
        strokeWidth={1}
      />

      <line
        x1={front[0]}
        y1={front[1]}
        x2={front2[0]}
        y2={front2[1]}
        stroke={desk.accent}
        strokeWidth={0.012 * s}
        strokeLinecap="round"
        opacity={0.9}
      />

      {/* الشاشة */}
      <IsoBox x={mx} y={my} z={mz} w={monW} d={0.03 * s} h={monH} top="#081428" right="#081428" left="#081428" />
      <polygon
        points={poly([
          project(mx + 0.018 * s, my + 0.03 * s, mz + 0.025 * s),
          project(mx + monW - 0.018 * s, my + 0.03 * s, mz + 0.025 * s),
          project(mx + monW - 0.018 * s, my + 0.03 * s, mz + monH - 0.025 * s),
          project(mx + 0.018 * s, my + 0.03 * s, mz + monH - 0.025 * s),
        ])}
        fill="url(#hq-screen)"
        opacity={desk.status === 'idle' ? 0.4 : 0.92}
      />
      {cfg.showDetail && (
        <g opacity={0.55}>
          {[0.36, 0.56, 0.76].map((t, k) => {
            const a = project(mx + 0.05 * s, my + 0.032 * s, mz + monH * t);
            const b = project(mx + monW * (k === 1 ? 0.62 : 0.85), my + 0.032 * s, mz + monH * t);
            return <line key={t} x1={a[0]} y1={a[1]} x2={b[0]} y2={b[1]} stroke="#eaf6ff" strokeWidth={0.01 * s} strokeLinecap="round" />;
          })}
        </g>
      )}

      {/* كيبورد */}
      <IsoBox
        x={cx - 0.09 * s}
        y={y0 + dd * 0.55}
        z={deskH}
        w={0.18 * s}
        d={0.055 * s}
        h={0.01 * s}
        top="#1b3560"
        right="#152a4d"
        left="#112240"
      />

      {/* كرسي */}
      <IsoBox
        x={cx - 0.085 * s}
        y={y0 + dd + 0.02 * s}
        z={0}
        w={0.17 * s}
        d={0.11 * s}
        h={0.1 * s}
        top={C.chairTop}
        right={C.chairRight}
        left={C.chairLeft}
      />

      {desk.plant && (
        <g>
          <IsoBox
            x={x0 + dw - 0.11 * s}
            y={y0 - 0.1 * s}
            z={0}
            w={0.1 * s}
            d={0.1 * s}
            h={0.1 * s}
            top={C.potTop}
            right={C.potRight}
            left={C.potLeft}
          />
          {[-0.04, 0, 0.04].map((dx, i) => {
            const c = project(x0 + dw - 0.06 * s + dx * s, y0 - 0.05 * s, 0.165 * s);
            return (
              <ellipse
                key={i}
                cx={c[0]}
                cy={c[1]}
                rx={0.032 * s}
                ry={0.055 * s}
                transform={`rotate(${dx > 0 ? 20 : dx < 0 ? -20 : 0} ${c[0]} ${c[1]})`}
                fill={i === 1 ? '#34a08c' : '#27786b'}
              />
            );
          })}
        </g>
      )}

      {!hidePerson && (
        <SeatedFigure s={s} cx={cx} cy={y0 + dd + 0.07 * s} person={person} state={desk.status} />
      )}
      {/* ضهر الكرسي بيتقفل فوق الشخص */}
      <IsoBox
        x={cx - 0.085 * s}
        y={y0 + dd + 0.11 * s}
        z={0}
        w={0.17 * s}
        d={0.03 * s}
        h={0.19 * s}
        top={C.chairTop}
        right={C.chairRight}
        left={C.chairLeft}
      />
    </g>
  );
}

function DeskLabel({
  cfg,
  desk,
  index,
  cx,
  cy,
  selected,
  onSelect,
}: {
  cfg: Cfg;
  desk: SceneDesk;
  index: number;
  cx: number;
  cy: number;
  selected: boolean;
  onSelect: (id: string) => void;
}) {
  const s = cfg.s;
  const { dw, dd } = geom(cfg, desk, cx, cy);
  const x = (cx - cy) * ISO;
  const sy = (cx + cy) / 2;
  const top = sy + 0.21 * s;
  const plateW = 0.58 * s;
  const plateH = 0.185 * s;
  const pillW = 0.58 * s;
  const pillH = 0.145 * s;

  const hitTop = sy - 0.5 * s;
  const hitH = 0.21 * s + plateH + 0.02 * s + (cfg.showPill ? pillH : 0) + 0.2 * s;

  return (
    <g
      className="hq-desk"
      role="button"
      tabIndex={0}
      aria-label={`${desk.short} — ${STATUS_LABEL[desk.status]}. اضغط لعرض التفاصيل`}
      onClick={() => onSelect(desk.id)}
      onKeyDown={(e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          onSelect(desk.id);
        }
      }}
    >
      <rect
        className="hq-hit"
        x={x - Math.max(0.55 * s, (dw + dd) * 0.6)}
        y={hitTop}
        width={Math.max(1.1 * s, (dw + dd) * 1.2)}
        height={hitH}
        rx={0.08 * s}
        fill="transparent"
      />

      {cfg.showLabels && (
        <g>
          <rect
            x={x - plateW / 2}
            y={top}
            width={plateW}
            height={plateH}
            rx={0.055 * s}
            fill="rgba(7,14,29,0.9)"
            stroke={selected ? desk.accent : 'rgba(120,165,235,0.35)'}
            strokeWidth={selected ? 2 : 1}
          />
          <text
            x={x}
            y={top + plateH * 0.72}
            textAnchor="middle"
            className="hq-plate"
            style={{ fontSize: cfg.plate }}
          >
            {desk.short}
          </text>
        </g>
      )}

      {cfg.showPill && (
        <g>
          <rect
            x={x - pillW / 2}
            y={top + plateH + 0.02 * s}
            width={pillW}
            height={pillH}
            rx={pillH / 2}
            fill={desk.status === 'waiting' ? 'rgba(80,56,140,0.5)' : 'rgba(14,32,56,0.9)'}
            stroke={desk.accent}
            strokeOpacity={0.4}
            strokeWidth={1}
          />
          <circle
            cx={x + pillW / 2 - 0.09 * s}
            cy={top + plateH + 0.02 * s + pillH / 2}
            r={0.022 * s}
            fill={desk.accent}
          />
          <text
            x={x - 0.03 * s}
            y={top + plateH + 0.02 * s + pillH * 0.7}
            textAnchor="middle"
            className="hq-pill-text"
            style={{ fontSize: cfg.pill }}
            fill={desk.accent}
          >
            {STATUS_LABEL[desk.status]}
          </text>
        </g>
      )}

      {cfg.badge > 0 && (
        <g>
          <circle cx={x} cy={sy + 0.26 * s} r={0.11 * s} fill="rgba(7,14,29,0.92)" stroke={desk.accent} strokeWidth={2} />
          <text x={x} y={sy + 0.26 * s + cfg.badge * 0.35} textAnchor="middle" className="hq-plate" style={{ fontSize: cfg.badge }}>
            {index + 1}
          </text>
        </g>
      )}
    </g>
  );
}

export function OfficeScene({
  variant,
  desks,
  links,
  handoffs,
  handoff,
  selectedId,
  onSelect,
}: {
  variant: 'wide' | 'phone';
  desks: SceneDesk[];
  links: [number, number][];
  handoffs: SceneHandoff[];
  handoff: ActiveHandoff;
  selectedId: string | null;
  onSelect: (id: string) => void;
}) {
  const cfg = variant === 'phone' ? PHONE : WIDE;
  const s = cfg.s;
  const m = 0.62 * s;
  const floor = m * 2 + 2 * s;
  const wallH = cfg.wallH;

  const cells: [number, number][] = [
    [0, 1],
    [0, 2],
    [1, 0],
    [1, 1],
    [1, 2],
    [2, 0],
    [2, 1],
    [2, 2],
  ];
  const spots = desks.map((d, i) => {
    const [gx, gy] = i === desks.length - 1 ? [0, 0] : cells[i % 8];
    return { cx: m + gx * s, cy: m + gy * s };
  });

  const order = desks.map((d, i) => i).sort((a, b) => spots[a].cx + spots[a].cy - (spots[b].cx + spots[b].cy));
  const anchor = (i: number): P => project(spots[i].cx, spots[i].cy, 0.5 * s);

  /* التسليم الحالي: واحد بس في المرة، واللي طالب هو اللي بيمشي */
  const active = handoff ? handoffs[handoff.index] : null;
  const fromIdx = active ? desks.findIndex((d) => d.id === active.from) : -1;
  const toIdx = active ? desks.findIndex((d) => d.id === active.to) : -1;
  const route = useMemo(
    () => (fromIdx >= 0 && toIdx >= 0 ? buildRoute(spots, desks, s, fromIdx, toIdx) : null),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [fromIdx, toIdx, s],
  );
  const envoyRef = useRef<SVGGElement>(null);

  useEffect(() => {
    const el = envoyRef.current;
    const svg = el?.ownerSVGElement;
    if (!el || !route || !handoff || !svg) return;
    /* النسخة المخفية من المشهد (الموبايل/الديسكتوب) مبتشغّلش الحركة */
    if (svg.getBoundingClientRect().width < 4) return;

    const place = (t: number) => {
      const [x, y] = pointAt(route, t);
      el.setAttribute('transform', `translate(${x.toFixed(1)} ${y.toFixed(1)})`);
    };

    if (handoff.phase === 'stand') {
      place(1);
      return;
    }

    const from = handoff.phase === 'walk' ? 0 : 1;
    const to = handoff.phase === 'walk' ? 1 : 0;
    let raf = 0;
    const tick = () => {
      const p = Math.min(1, (Date.now() - handoff.startedAt) / WALK_MS);
      const eased = p < 0.5 ? 2 * p * p : 1 - Math.pow(-2 * p + 2, 2) / 2;
      place(from + (to - from) * eased);
      if (p < 1) raf = requestAnimationFrame(tick);
    };
    tick();
    return () => cancelAnimationFrame(raf);
  }, [handoff, route]);

  const floorPts = poly([project(0, 0, 0), project(floor, 0, 0), project(floor, floor, 0), project(0, floor, 0)]);

  return (
    <svg
      className="hq-svg"
      viewBox={cfg.vb}
      role="img"
      aria-label="خريطة المكتب: تسعة مكاتب على أرضية واحدة، لكل مكتب شاشة وكرسي واسم وحالة، ومسارات عمل متحركة بين المكاتب"
    >
      <defs>
        <radialGradient id="hq-floor" cx="50%" cy="42%" r="68%">
          <stop offset="0%" stopColor="#17335f" />
          <stop offset="65%" stopColor="#0f2247" />
          <stop offset="100%" stopColor="#0a1730" />
        </radialGradient>
        <linearGradient id="hq-wallL" x1="0" y1="0" x2="0.3" y2="1">
          <stop offset="0%" stopColor="#18325c" />
          <stop offset="100%" stopColor="#0c1c37" />
        </linearGradient>
        <linearGradient id="hq-wallR" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#1c3a6b" />
          <stop offset="100%" stopColor="#0d1f3c" />
        </linearGradient>
        <radialGradient id="hq-shadow">
          <stop offset="0%" stopColor="#020610" stopOpacity="0.5" />
          <stop offset="100%" stopColor="#020610" stopOpacity="0" />
        </radialGradient>
        <linearGradient id="hq-screen" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#4ce3f2" stopOpacity="0.9" />
          <stop offset="55%" stopColor="#6b9bff" stopOpacity="0.75" />
          <stop offset="100%" stopColor="#b189ff" stopOpacity="0.85" />
        </linearGradient>
        <linearGradient id="hq-flow" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#4ce3f2" />
          <stop offset="100%" stopColor="#b189ff" />
        </linearGradient>
        <clipPath id="hq-clip">
          <polygon points={floorPts} />
        </clipPath>
      </defs>

      {/* الحوائط */}
      <polygon
        points={poly([project(0, 0, 0), project(0, floor, 0), project(0, floor, wallH), project(0, 0, wallH)])}
        fill="url(#hq-wallL)"
      />
      <polygon
        points={poly([project(0, 0, 0), project(floor, 0, 0), project(floor, 0, wallH), project(0, 0, wallH)])}
        fill="url(#hq-wallR)"
      />

      {/* الأرضية */}
      <polygon points={floorPts} fill="url(#hq-floor)" />
      <g clipPath="url(#hq-clip)" opacity={0.45}>
        {Array.from({ length: 8 }).map((_, k) => {
          const t = (floor / 8) * (k + 1);
          const a = project(t, 0, 0);
          const b = project(t, floor, 0);
          const c = project(0, t, 0);
          const d = project(floor, t, 0);
          return (
            <g key={k}>
              <line x1={a[0]} y1={a[1]} x2={b[0]} y2={b[1]} stroke="#2f5f9c" strokeWidth={1} strokeOpacity={0.55} />
              <line x1={c[0]} y1={c[1]} x2={d[0]} y2={d[1]} stroke="#2f5f9c" strokeWidth={1} strokeOpacity={0.55} />
            </g>
          );
        })}
      </g>
      <polygon points={floorPts} fill="none" stroke="#3d78b8" strokeWidth={0.012 * s} strokeOpacity={0.85} />
      {[0.36, 0.62].map((inset) => (
        <polygon
          key={inset}
          points={poly([
            project(inset * s, inset * s, 0),
            project(floor - inset * s, inset * s, 0),
            project(floor - inset * s, floor - inset * s, 0),
            project(inset * s, floor - inset * s, 0),
          ])}
          fill="none"
          stroke="#4b8ccb"
          strokeWidth={1}
          strokeOpacity={inset > 0.5 ? 0.22 : 0.34}
        />
      ))}
      {[
        [0.13 * s, 0.13 * s],
        [0.13 * s, floor - 0.13 * s],
        [floor - 0.13 * s, 0.13 * s],
        [floor - 0.16 * s, floor - 0.16 * s],
      ].map(([px, py], i) => {
        const c = project(px, py, 0);
        return (
          <g key={i}>
            <ellipse cx={c[0]} cy={c[1] + 0.02 * s} rx={0.14 * s} ry={0.07 * s} fill="url(#hq-shadow)" />
            <IsoBox x={px - 0.06 * s} y={py - 0.06 * s} z={0} w={0.12 * s} d={0.12 * s} h={0.11 * s} top={C.potTop} right={C.potRight} left={C.potLeft} />
            {[-0.045, 0, 0.045].map((dx, k) => {
              const p = project(px + dx * s, py, 0.18 * s);
              return (
                <ellipse
                  key={k}
                  cx={p[0]}
                  cy={p[1]}
                  rx={0.036 * s}
                  ry={0.065 * s}
                  transform={`rotate(${dx > 0 ? 22 : dx < 0 ? -22 : 0} ${p[0]} ${p[1]})`}
                  fill={k === 1 ? '#37a58f' : '#2a8074'}
                />
              );
            })}
          </g>
        );
      })}
      {/* خط القاعدة على الحوائط */}
      <line
        x1={project(0, 0, 0)[0]}
        y1={project(0, 0, 0)[1]}
        x2={project(0, floor, 0)[0]}
        y2={project(0, floor, 0)[1]}
        stroke="#3d78b8"
        strokeWidth={0.014 * s}
        strokeOpacity={0.7}
      />
      <line
        x1={project(0, 0, 0)[0]}
        y1={project(0, 0, 0)[1]}
        x2={project(floor, 0, 0)[0]}
        y2={project(floor, 0, 0)[1]}
        stroke="#3d78b8"
        strokeWidth={0.014 * s}
        strokeOpacity={0.7}
      />

      {/* شاشة الحائط */}
      <g>
        <polygon
          points={poly([
            project(0.75 * s, 0, 0.5 * wallH),
            project(2.45 * s, 0, 0.5 * wallH),
            project(2.45 * s, 0, 0.98 * wallH),
            project(0.75 * s, 0, 0.98 * wallH),
          ])}
          fill="#06101f"
          stroke="#3d78b8"
          strokeWidth={0.012 * s}
        />
        <polygon
          points={poly([
            project(0.85 * s, 0, 0.56 * wallH),
            project(2.35 * s, 0, 0.56 * wallH),
            project(2.35 * s, 0, 0.92 * wallH),
            project(0.85 * s, 0, 0.92 * wallH),
          ])}
          fill="#0b2140"
          opacity={0.85}
        />
        {[0.42, 0.62, 0.32, 0.8, 0.54].map((h, k) => {
          const u0 = 0.95 * s + k * 0.27 * s;
          const z0 = 0.6 * wallH;
          const z1 = 0.6 * wallH + h * 0.28 * wallH;
          return (
            <polygon
              key={k}
              points={poly([
                project(u0, 0, z0),
                project(u0 + 0.15 * s, 0, z0),
                project(u0 + 0.15 * s, 0, z1),
                project(u0, 0, z1),
              ])}
              fill={k === 3 ? '#b189ff' : '#4ce3f2'}
              opacity={0.55 + k * 0.07}
            />
          );
        })}
        <circle cx={project(2.28 * s, 0, 0.9 * wallH)[0]} cy={project(2.28 * s, 0, 0.9 * wallH)[1]} r={0.02 * s} fill="#4ce3f2">
          <animate attributeName="opacity" values="1;.2;1" dur="2.6s" repeatCount="indefinite" />
        </circle>
      </g>

      {/* لوحة الحائط التانية */}
      <g>
        <polygon
          points={poly([
            project(0, 0.8 * s, 0.54 * wallH),
            project(0, 1.85 * s, 0.54 * wallH),
            project(0, 1.85 * s, 0.94 * wallH),
            project(0, 0.8 * s, 0.94 * wallH),
          ])}
          fill="#0a1830"
          stroke="#3d78b8"
          strokeWidth={0.012 * s}
        />
        {[0.62, 0.72, 0.82, 0.88].map((t, k) => {
          const a = project(0, 0.9 * s, t * wallH);
          const b = project(0, (1.7 - k * 0.14) * s, t * wallH);
          return <line key={k} x1={a[0]} y1={a[1]} x2={b[0]} y2={b[1]} stroke="#8fc2ee" strokeWidth={0.01 * s} strokeOpacity={0.55} strokeLinecap="round" />;
        })}
      </g>

      {/* المكاتب */}
      {order.map((i) => (
        <DeskBody
          key={desks[i].id}
          cfg={cfg}
          desk={desks[i]}
          cx={spots[i].cx}
          cy={spots[i].cy}
          selected={selectedId === desks[i].id}
          person={PEOPLE[i % PEOPLE.length]}
          hidePerson={i === fromIdx}
          receiving={!!active && desks[i].id === active.to}
        />
      ))}

      {active && route && fromIdx >= 0 && toIdx >= 0 && (
        <g ref={envoyRef} className="hq-envoy-layer">
          <circle className="hq-envoy-glow" r={0.2 * s} fill={desks[fromIdx]?.accent ?? '#3ee0f0'} opacity={0.22} />
          <Envoy
            s={s * (variant === 'phone' ? 1.35 : 1.18)}
            person={PEOPLE[fromIdx % PEOPLE.length]}
            walking={handoff?.phase !== 'stand'}
            standing={handoff?.phase === 'stand'}
          />
        </g>
      )}

      {/* مسارات العمل */}
      <g className="hq-flows">
        {links.map(([from, to], k) => {
          const a = anchor(from);
          const b = anchor(to);
          const lift = 0.28 * s + Math.abs(a[0] - b[0]) * 0.12;
          const d = `M ${a[0].toFixed(1)} ${a[1].toFixed(1)} C ${a[0].toFixed(1)} ${(a[1] - lift).toFixed(1)}, ${b[0].toFixed(1)} ${(
            b[1] - lift
          ).toFixed(1)}, ${b[0].toFixed(1)} ${b[1].toFixed(1)}`;
          return (
            <g key={k}>
              <path
                d={d}
                fill="none"
                stroke="url(#hq-flow)"
                strokeWidth={0.011 * s}
                strokeOpacity={0.42}
                strokeLinecap="round"
                className="hq-flow"
                style={{ animationDelay: `${k * 0.24}s` }}
              />
              {k % 2 === 0 && (
                <path
                  d={d}
                  fill="none"
                  stroke="#d3f8ff"
                  strokeWidth={0.018 * s}
                  strokeLinecap="round"
                  className="hq-comet"
                  style={{ animationDelay: `${k * 0.6}s` }}
                />
              )}
            </g>
          );
        })}
      </g>


      {/* اللوحات والأسماء فوق كل حاجة */}
      {order.map((i) => (
        <DeskLabel
          key={desks[i].id}
          cfg={cfg}
          desk={desks[i]}
          index={i}
          cx={spots[i].cx}
          cy={spots[i].cy}
          selected={selectedId === desks[i].id}
          onSelect={onSelect}
        />
      ))}
    </svg>
  );
}
