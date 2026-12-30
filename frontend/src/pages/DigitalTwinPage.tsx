import { useEffect, useRef, useState } from 'react';
import {
  Compass,
  Pause,
  Play,
  RotateCcw,
  ShieldAlert,
  Sliders,
} from 'lucide-react';
import { StatusBadge } from '../components/StatusBadge';

interface StationMeta {
  id: string;
  name: string;
  module: string;
  x: number;
  accent: string;
  kind: 'press' | 'weld' | 'scan' | 'assemble' | 'defect' | 'gate';
}

interface VehicleUnit {
  id: number;
  pos: number; // -4.8 .. +4.8 along main conveyor X axis
  defective: boolean;
  reworkOffsetZ: number;
  scanned: boolean;
}

interface Spark {
  x: number;
  y: number;
  z: number;
  vx: number;
  vy: number;
  vz: number;
  life: number;
}

const STATIONS: StationMeta[] = [
  { id: 'S1', name: 'Stamping Press', module: 'M5 Sensors', x: -3.9, accent: '#38bdf8', kind: 'press' },
  { id: 'S2', name: 'Robotic Welding', module: 'M5 Sensors', x: -2.35, accent: '#f59e0b', kind: 'weld' },
  { id: 'S3', name: 'Component Vision', module: 'M1 YOLO', x: -0.8, accent: '#22d3ee', kind: 'scan' },
  { id: 'S4', name: 'Assembly Check', module: 'M2 Rules', x: 0.8, accent: '#60a5fa', kind: 'assemble' },
  { id: 'S5', name: 'Defect Scan', module: 'M3 Vision', x: 2.35, accent: '#fb7185', kind: 'defect' },
  { id: 'S6', name: 'Quality Gate', module: 'M4 SECOM', x: 3.9, accent: '#34d399', kind: 'gate' },
];

export function DigitalTwinPage() {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [running, setRunning] = useState(true);
  const [autoOrbit, setAutoOrbit] = useState(true);
  const [speed, setSpeed] = useState(1.0);
  const [stats, setStats] = useState({ passed: 0, flagged: 0, activeUnit: 101, activeStation: 'S1' });
  const [defectQueued, setDefectQueued] = useState(false);

  // Mutable animation refs so 60 FPS loop never triggers React re-render thrashing
  const stateRef = useRef({
    yaw: -0.62,
    pitch: 0.52,
    zoom: 1.0,
    running: true,
    autoOrbit: true,
    speed: 1.0,
    defectQueued: false,
    dragging: false,
    lastX: 0,
    lastY: 0,
    nextId: 104,
    passed: 0,
    flagged: 0,
    time: 0,
    vehicles: [
      { id: 101, pos: -3.4, defective: false, reworkOffsetZ: 0, scanned: false },
      { id: 102, pos: -0.4, defective: false, reworkOffsetZ: 0, scanned: false },
      { id: 103, pos: 2.6, defective: false, reworkOffsetZ: 0, scanned: false },
    ] as VehicleUnit[],
    sparks: [] as Spark[],
  });

  useEffect(() => {
    stateRef.current.running = running;
  }, [running]);
  useEffect(() => {
    stateRef.current.autoOrbit = autoOrbit;
  }, [autoOrbit]);
  useEffect(() => {
    stateRef.current.speed = speed;
  }, [speed]);
  useEffect(() => {
    stateRef.current.defectQueued = defectQueued;
  }, [defectQueued]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    let rafId = 0;
    let lastTs = performance.now();
    let statsTimer = 0;

    // 3D rotation + perspective projection
    const project = (x: number, y: number, z: number, W: number, H: number) => {
      const s = stateRef.current;
      const cy = Math.cos(s.yaw);
      const sy = Math.sin(s.yaw);
      const cp = Math.cos(s.pitch);
      const sp = Math.sin(s.pitch);

      // Yaw around Y axis
      const x1 = x * cy - z * sy;
      const z1 = x * sy + z * cy;
      // Pitch around X axis
      const y2 = y * cp - z1 * sp;
      const z2 = y * sp + z1 * cp;

      const camDist = 13.5 / s.zoom;
      const persp = 900 / Math.max(2.5, camDist + z2);
      return {
        sx: W / 2 + x1 * persp,
        sy: H / 2 + 24 - y2 * persp,
        depth: z2,
        scale: persp,
      };
    };

    const drawBox = (
      cx: number,
      cy: number,
      cz: number,
      wx: number,
      wy: number,
      wz: number,
      colors: { top: string; left: string; right: string; stroke?: string },
      W: number,
      H: number
    ) => {
      const hx = wx / 2;
      const hy = wy / 2;
      const hz = wz / 2;
      const verts = [
        [cx - hx, cy - hy, cz - hz], // 0
        [cx + hx, cy - hy, cz - hz], // 1
        [cx + hx, cy + hy, cz - hz], // 2
        [cx - hx, cy + hy, cz - hz], // 3
        [cx - hx, cy - hy, cz + hz], // 4
        [cx + hx, cy - hy, cz + hz], // 5
        [cx + hx, cy + hy, cz + hz], // 6
        [cx - hx, cy + hy, cz + hz], // 7
      ].map(([x, y, z]) => project(x, y, z, W, H));

      const faces = [
        { idx: [3, 2, 6, 7], color: colors.top },
        { idx: [0, 3, 7, 4], color: colors.left },
        { idx: [1, 2, 6, 5], color: colors.right },
        { idx: [4, 5, 6, 7], color: colors.left },
        { idx: [0, 1, 2, 3], color: colors.right },
      ];
      faces.sort(
        (a, b) =>
          b.idx.reduce((acc, i) => acc + verts[i].depth, 0) -
          a.idx.reduce((acc, i) => acc + verts[i].depth, 0)
      );

      for (const f of faces) {
        ctx.beginPath();
        f.idx.forEach((vi, i) => {
          const p = verts[vi];
          if (i === 0) ctx.moveTo(p.sx, p.sy);
          else ctx.lineTo(p.sx, p.sy);
        });
        ctx.closePath();
        ctx.fillStyle = f.color;
        ctx.fill();
        if (colors.stroke) {
          ctx.strokeStyle = colors.stroke;
          ctx.lineWidth = 0.9;
          ctx.stroke();
        }
      }
    };

    const drawFrame = (ts: number) => {
      const dt = Math.min(0.05, (ts - lastTs) / 1000);
      lastTs = ts;
      const s = stateRef.current;

      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const rect = canvas.getBoundingClientRect();
      const targetW = Math.max(320, Math.round(rect.width * dpr));
      const targetH = Math.max(320, Math.round(rect.height * dpr));
      if (canvas.width !== targetW || canvas.height !== targetH) {
        canvas.width = targetW;
        canvas.height = targetH;
      }
      ctx.save();
      ctx.scale(dpr, dpr);
      const W = rect.width;
      const H = rect.height;

      // Ambient dark industrial backdrop
      const bgGrad = ctx.createRadialGradient(W * 0.5, H * 0.35, 30, W * 0.5, H * 0.5, W * 0.72);
      bgGrad.addColorStop(0, '#0f1d38');
      bgGrad.addColorStop(0.6, '#070e1d');
      bgGrad.addColorStop(1, '#04070f');
      ctx.fillStyle = bgGrad;
      ctx.fillRect(0, 0, W, H);

      if (s.autoOrbit && !s.dragging) {
        s.yaw = -0.62 + Math.sin(s.time * 0.28) * 0.24;
      }

      if (s.running) {
        s.time += dt * s.speed;
        for (const v of s.vehicles) {
          v.pos += dt * 1.15 * s.speed;
          // At defect station, divert flagged vehicles down the rework spur (+Z)
          if (v.defective && v.pos > 2.15) {
            v.reworkOffsetZ = Math.min(1.65, v.reworkOffsetZ + dt * 2.1 * s.speed);
          }
          if (v.pos > 5.05) {
            if (v.defective) s.flagged += 1;
            else s.passed += 1;
            v.pos = -5.05;
            v.id = s.nextId++;
            v.reworkOffsetZ = 0;
            v.scanned = false;
            v.defective = s.defectQueued;
            if (s.defectQueued) {
              s.defectQueued = false;
              setDefectQueued(false);
            }
          }
        }

        // Emit weld sparks at S2
        if (Math.random() < 0.55) {
          s.sparks.push({
            x: -2.35 + (Math.random() - 0.5) * 0.16,
            y: 0.42,
            z: (Math.random() - 0.5) * 0.18,
            vx: (Math.random() - 0.5) * 1.8,
            vy: Math.random() * 2.4 + 0.6,
            vz: (Math.random() - 0.5) * 1.8,
            life: 0.45 + Math.random() * 0.35,
          });
        }
        for (const sp of s.sparks) {
          sp.x += sp.vx * dt;
          sp.y += sp.vy * dt;
          sp.z += sp.vz * dt;
          sp.vy -= 6.5 * dt;
          sp.life -= dt;
        }
        s.sparks = s.sparks.filter((sp) => sp.life > 0 && sp.y > 0);
      }

      // Draw 3D Factory Floor Grid
      ctx.lineWidth = 1;
      for (let gx = -6; gx <= 6; gx += 1) {
        const a = project(gx, 0, -3.2, W, H);
        const b = project(gx, 0, 3.2, W, H);
        ctx.strokeStyle = gx % 2 === 0 ? 'rgba(56, 189, 248, 0.16)' : 'rgba(56, 189, 248, 0.07)';
        ctx.beginPath();
        ctx.moveTo(a.sx, a.sy);
        ctx.lineTo(b.sx, b.sy);
        ctx.stroke();
      }
      for (let gz = -3; gz <= 3; gz += 1) {
        const a = project(-6, 0, gz, W, H);
        const b = project(6, 0, gz, W, H);
        ctx.strokeStyle = 'rgba(56, 189, 248, 0.10)';
        ctx.beginPath();
        ctx.moveTo(a.sx, a.sy);
        ctx.lineTo(b.sx, b.sy);
        ctx.stroke();
      }

      // Main Conveyor Belt Base
      drawBox(0, 0.09, 0, 10.6, 0.18, 1.05, {
        top: '#17253e',
        left: '#0c1526',
        right: '#101d34',
        stroke: 'rgba(34, 211, 238, 0.35)',
      }, W, H);

      // Rework Spur Belt (+Z off Defect Station S5)
      drawBox(3.4, 0.07, 1.45, 2.7, 0.14, 0.72, {
        top: '#311524',
        left: '#1a0c14',
        right: '#25111c',
        stroke: 'rgba(244, 63, 94, 0.4)',
      }, W, H);

      // Moving Conveyor Rollers / Slats
      const rollerOffset = (s.time * 1.15) % 0.65;
      for (let rx = -5.0 + rollerOffset; rx <= 5.0; rx += 0.65) {
        const p1 = project(rx, 0.185, -0.45, W, H);
        const p2 = project(rx, 0.185, 0.45, W, H);
        ctx.strokeStyle = 'rgba(148, 163, 184, 0.25)';
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.moveTo(p1.sx, p1.sy);
        ctx.lineTo(p2.sx, p2.sy);
        ctx.stroke();
      }

      // Collect depth-sorted drawables (stations + vehicles)
      const drawables: Array<{ depth: number; draw: () => void }> = [];

      // Vehicles
      for (const v of s.vehicles) {
        const d = project(v.pos, 0.4, v.reworkOffsetZ, W, H).depth;
        drawables.push({
          depth: d,
          draw: () => {
            const bodyColors = v.defective
              ? { top: '#fb7185', left: '#e11d48', right: '#9f1239', stroke: '#fecdd3' }
              : { top: '#38bdf8', left: '#0284c7', right: '#0369a1', stroke: '#bae6fd' };
            // Ground shadow glow
            const sh = project(v.pos, 0.19, v.reworkOffsetZ, W, H);
            ctx.fillStyle = v.defective ? 'rgba(244,63,94,0.28)' : 'rgba(34,211,238,0.24)';
            ctx.beginPath();
            ctx.ellipse(sh.sx, sh.sy, 26 * s.zoom, 10 * s.zoom, 0, 0, Math.PI * 2);
            ctx.fill();
            // Lower chassis
            drawBox(v.pos, 0.34, v.reworkOffsetZ, 0.96, 0.28, 0.56, bodyColors, W, H);
            // Upper cabin
            drawBox(v.pos - 0.06, 0.56, v.reworkOffsetZ, 0.52, 0.20, 0.48, {
              top: v.defective ? '#fda4af' : '#7dd3fc',
              left: '#1e293b',
              right: '#0f172a',
              stroke: 'rgba(255,255,255,0.45)',
            }, W, H);
            // Floating vehicle ID tag
            const tag = project(v.pos, 0.98, v.reworkOffsetZ, W, H);
            ctx.font = '600 11px ui-monospace, monospace';
            ctx.textAlign = 'center';
            ctx.fillStyle = v.defective ? '#fda4af' : '#e0f2fe';
            ctx.fillText(`VEH-${v.id}${v.defective ? ' [DEF]' : ''}`, tag.sx, tag.sy);
            ctx.textAlign = 'left';
          },
        });
      }

      // 3D Inspection Stations & Gantries
      for (const st of STATIONS) {
        const d = project(st.x, 1.0, -0.7, W, H).depth;
        drawables.push({
          depth: d,
          draw: () => {
            // Left & right gantry pillars
            drawBox(st.x, 0.85, -0.68, 0.16, 1.7, 0.16, {
              top: '#475569', left: '#1e293b', right: '#0f172a', stroke: st.accent,
            }, W, H);
            drawBox(st.x, 0.85, 0.68, 0.16, 1.7, 0.16, {
              top: '#475569', left: '#1e293b', right: '#0f172a', stroke: st.accent,
            }, W, H);
            // Overhead gantry bridge
            drawBox(st.x, 1.72, 0, 0.28, 0.22, 1.56, {
              top: '#334155', left: '#1e293b', right: '#0f172a', stroke: st.accent,
            }, W, H);

            // Animated laser scan curtain for vision stations
            if (st.kind === 'scan' || st.kind === 'defect' || st.kind === 'assemble') {
              const pulse = 0.16 + 0.14 * Math.sin(s.time * 4.5 + st.x);
              const tL = project(st.x, 1.62, -0.52, W, H);
              const tR = project(st.x, 1.62, 0.52, W, H);
              const bR = project(st.x, 0.18, 0.52, W, H);
              const bL = project(st.x, 0.18, -0.52, W, H);
              ctx.fillStyle = st.kind === 'defect'
                ? `rgba(251, 113, 133, ${pulse})`
                : `rgba(34, 211, 238, ${pulse})`;
              ctx.beginPath();
              ctx.moveTo(tL.sx, tL.sy);
              ctx.lineTo(tR.sx, tR.sy);
              ctx.lineTo(bR.sx, bR.sy);
              ctx.lineTo(bL.sx, bL.sy);
              ctx.closePath();
              ctx.fill();
            }

            // Animated stamping piston for S1
            if (st.kind === 'press') {
              const pistonY = 1.05 + Math.sin(s.time * 3.8) * 0.28;
              drawBox(st.x, pistonY, 0, 0.45, 0.42, 0.62, {
                top: '#60a5fa', left: '#1d4ed8', right: '#1e3a8a', stroke: '#93c5fd',
              }, W, H);
            }

            // Articulated robotic arm for S2 welding
            if (st.kind === 'weld') {
              const swing = Math.sin(s.time * 4.2) * 0.25;
              const base = project(st.x, 1.6, -0.35, W, H);
              const elbow = project(st.x + swing, 1.05, -0.15, W, H);
              const tip = project(st.x + swing * 0.6, 0.5, 0, W, H);
              ctx.strokeStyle = '#fbbf24';
              ctx.lineWidth = 4;
              ctx.lineCap = 'round';
              ctx.beginPath();
              ctx.moveTo(base.sx, base.sy);
              ctx.lineTo(elbow.sx, elbow.sy);
              ctx.lineTo(tip.sx, tip.sy);
              ctx.stroke();
              ctx.fillStyle = '#fef08a';
              ctx.beginPath();
              ctx.arc(tip.sx, tip.sy, 4.5, 0, Math.PI * 2);
              ctx.fill();
            }

            // Beacon status light
            const beacon = project(st.x, 1.98, 0, W, H);
            ctx.fillStyle = st.accent;
            ctx.beginPath();
            ctx.arc(beacon.sx, beacon.sy, 4.5, 0, Math.PI * 2);
            ctx.fill();

            // Station floating label
            const lbl = project(st.x, 2.28, 0, W, H);
            ctx.font = '600 11px Inter, system-ui, sans-serif';
            ctx.textAlign = 'center';
            ctx.fillStyle = '#f8fafc';
            ctx.fillText(`${st.id} · ${st.name}`, lbl.sx, lbl.sy);
            ctx.font = '10px ui-monospace, monospace';
            ctx.fillStyle = st.accent;
            ctx.fillText(st.module, lbl.sx, lbl.sy + 13);
            ctx.textAlign = 'left';
          },
        });
      }

      drawables.sort((a, b) => b.depth - a.depth);
      for (const item of drawables) item.draw();

      // Weld sparks
      for (const sp of s.sparks) {
        const p = project(sp.x, sp.y, sp.z, W, H);
        ctx.fillStyle = `rgba(253, 224, 71, ${Math.min(1, sp.life * 2)})`;
        ctx.beginPath();
        ctx.arc(p.sx, p.sy, 2.2, 0, Math.PI * 2);
        ctx.fill();
      }

      ctx.restore();

      statsTimer += dt;
      if (statsTimer > 0.25) {
        statsTimer = 0;
        const lead = s.vehicles[0];
        const near = STATIONS.reduce((best, cur) =>
          Math.abs(cur.x - lead.pos) < Math.abs(best.x - lead.pos) ? cur : best
        );
        setStats({
          passed: s.passed,
          flagged: s.flagged,
          activeUnit: lead.id,
          activeStation: near.id,
        });
      }

      rafId = requestAnimationFrame(drawFrame);
    };

    rafId = requestAnimationFrame(drawFrame);
    return () => cancelAnimationFrame(rafId);
  }, []);

  const handlePointerDown = (e: React.PointerEvent<HTMLCanvasElement>) => {
    stateRef.current.dragging = true;
    stateRef.current.lastX = e.clientX;
    stateRef.current.lastY = e.clientY;
    e.currentTarget.setPointerCapture(e.pointerId);
  };

  const handlePointerMove = (e: React.PointerEvent<HTMLCanvasElement>) => {
    if (!stateRef.current.dragging) return;
    const dx = e.clientX - stateRef.current.lastX;
    const dy = e.clientY - stateRef.current.lastY;
    stateRef.current.lastX = e.clientX;
    stateRef.current.lastY = e.clientY;
    stateRef.current.yaw += dx * 0.008;
    stateRef.current.pitch = Math.max(0.22, Math.min(1.05, stateRef.current.pitch + dy * 0.006));
  };

  const handlePointerUp = () => {
    stateRef.current.dragging = false;
  };

  return (
    <div className="space-y-6">
      <section className="flex flex-col justify-between gap-4 border-b border-slate-800/80 pb-5 md:flex-row md:items-end">
        <div>
          <span className="font-mono text-xs text-cyan-400">3D DIGITAL TWIN · INTERACTIVE SIMULATION</span>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight text-white sm:text-3xl">
            3D Smart Automobile Assembly Line
          </h1>
          <p className="mt-1 max-w-2xl text-sm text-slate-400">
            Drag to orbit the 3D factory floor, inject simulated defects to watch rework routing,
            and inspect each AI checkpoint in motion. <strong>Software simulation only.</strong>
          </p>
        </div>
        <StatusBadge variant="amber">Simulated 3D Floor</StatusBadge>
      </section>

      {/* Controls Bar */}
      <div className="surface-panel flex flex-wrap items-center gap-3 p-4">
        <button
          id="twin-play-pause"
          type="button"
          onClick={() => setRunning((r) => !r)}
          className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-500 px-3.5 py-2 text-xs font-semibold text-obsidian transition hover:bg-cyan-400"
        >
          {running ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
          {running ? 'Pause Line' : 'Resume Line'}
        </button>

        <button
          id="twin-inject-defect"
          type="button"
          onClick={() => setDefectQueued(true)}
          className="inline-flex items-center gap-1.5 rounded-lg border border-rose-500/40 bg-rose-950/35 px-3.5 py-2 text-xs font-medium text-rose-200 transition hover:bg-rose-950/60"
        >
          <ShieldAlert className="h-3.5 w-3.5" />
          {defectQueued ? 'Defect Queued!' : 'Inject Simulated Defect'}
        </button>

        <button
          type="button"
          onClick={() => setAutoOrbit((a) => !a)}
          className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-2 text-xs font-medium transition ${
            autoOrbit
              ? 'border-cyan-500/40 bg-cyan-500/10 text-cyan-200'
              : 'border-slate-700 bg-navy-900 text-slate-300'
          }`}
        >
          <Compass className="h-3.5 w-3.5" />
          Auto-Orbit: {autoOrbit ? 'On' : 'Off'}
        </button>

        <label className="inline-flex items-center gap-2 text-xs text-slate-300">
          <Sliders className="h-3.5 w-3.5 text-cyan-400" />
          Speed {speed.toFixed(1)}x
          <input
            type="range"
            min={0.4}
            max={2.4}
            step={0.2}
            value={speed}
            onChange={(e) => setSpeed(Number(e.target.value))}
            className="w-24 accent-cyan-400"
          />
        </label>

        <button
          type="button"
          onClick={() => {
            stateRef.current.yaw = -0.62;
            stateRef.current.pitch = 0.52;
            stateRef.current.zoom = 1.0;
            stateRef.current.passed = 0;
            stateRef.current.flagged = 0;
            setStats({ passed: 0, flagged: 0, activeUnit: 101, activeStation: 'S1' });
          }}
          className="ml-auto inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-navy-900 px-3 py-2 text-xs text-slate-300 hover:text-white"
        >
          <RotateCcw className="h-3.5 w-3.5" />
          Reset View
        </button>
      </div>

      {/* 3D Interactive Viewport */}
      <div className="surface-panel relative overflow-hidden p-1.5">
        <canvas
          ref={canvasRef}
          onPointerDown={handlePointerDown}
          onPointerMove={handlePointerMove}
          onPointerUp={handlePointerUp}
          onPointerCancel={handlePointerUp}
          className="h-[460px] w-full cursor-grab rounded-lg active:cursor-grabbing touch-none"
        />
        <div className="pointer-events-none absolute left-4 top-4 rounded-lg border border-slate-700/70 bg-obsidian/75 px-3 py-2 font-mono text-xs backdrop-blur-md">
          <span className="text-slate-400">Drag to orbit · </span>
          <span className="text-cyan-300">Lead: VEH-{stats.activeUnit} @ {stats.activeStation}</span>
        </div>
        <div className="pointer-events-none absolute bottom-4 right-4 flex gap-3 rounded-lg border border-slate-700/70 bg-obsidian/75 px-3 py-2 font-mono text-xs backdrop-blur-md">
          <span className="text-emerald-300">PASS: {stats.passed}</span>
          <span className="text-rose-300">REWORK: {stats.flagged}</span>
        </div>
      </div>

      {/* 3D Hover-Tilt Station Legend Cards */}
      <section className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-6">
        {STATIONS.map((st) => (
          <div key={st.id} className="surface-panel card-3d p-4">
            <div className="flex items-center justify-between font-mono text-xs">
              <span className="text-slate-400">{st.id}</span>
              <span
                className="h-2.5 w-2.5 rounded-full"
                style={{ backgroundColor: st.accent, boxShadow: `0 0 10px ${st.accent}` }}
              />
            </div>
            <p className="mt-2 text-sm font-semibold text-white">{st.name}</p>
            <p className="mt-0.5 font-mono text-[11px]" style={{ color: st.accent }}>
              {st.module}
            </p>
          </div>
        ))}
      </section>
    </div>
  );
}
