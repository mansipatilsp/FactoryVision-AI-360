import { useCallback, useEffect, useRef, useState } from 'react';
import axios from 'axios';
import {
  AlertTriangle,
  Camera,
  CameraOff,
  CheckCircle2,
  History,
  ImagePlus,
  Loader2,
  ScanEye,
} from 'lucide-react';
import { StatusBadge } from '../components/StatusBadge';
import {
  detectDefects,
  fetchDefectHistory,
  fetchDefectModelInfo,
  resolveApiAssetUrl,
} from '../services/api';
import type { DefectInspectionRecord, DefectModelInfo } from '../types/defects';

export function DefectDetectionPage() {
  const [modelInfo, setModelInfo] = useState<DefectModelInfo | null>(null);
  const [history, setHistory] = useState<DefectInspectionRecord[]>([]);
  const [mode, setMode] = useState<'upload' | 'webcam'>('upload');
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [confidence, setConfidence] = useState(0.25);
  const [result, setResult] = useState<DefectInspectionRecord | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Webcam state
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const inFlightRef = useRef(false);
  const [cameraActive, setCameraActive] = useState(false);
  const [autoScan, setAutoScan] = useState(false);

  const loadMetadata = useCallback(async () => {
    try {
      const [info, hist] = await Promise.all([
        fetchDefectModelInfo(),
        fetchDefectHistory(15),
      ]);
      setModelInfo(info);
      setHistory(hist.results);
    } catch (err) {
      setError(axios.isAxiosError(err) ? (err.response?.data?.detail ?? err.message) : 'Failed to load defect model status.');
    }
  }, []);

  useEffect(() => {
    void loadMetadata();
  }, [loadMetadata]);

  const stopCamera = useCallback(() => {
    setAutoScan(false);
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
    setCameraActive(false);
  }, []);

  useEffect(() => {
    return () => {
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((track) => track.stop());
      }
    };
  }, []);

  const startCamera = async () => {
    setError(null);
    if (!navigator.mediaDevices?.getUserMedia) {
      setError('Camera API is unavailable in this browser context. Use Image Upload or scripts/live_cam_yolo.py.');
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { width: { ideal: 1280 }, height: { ideal: 720 }, facingMode: 'environment' },
        audio: false,
      });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
      }
      setCameraActive(true);
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Camera permission denied.';
      setError(`Unable to start MacBook webcam: ${msg}`);
    }
  };

  const inspectBlob = useCallback(
    async (blob: Blob, filename: string, source: 'upload' | 'webcam') => {
      if (inFlightRef.current) return;
      inFlightRef.current = true;
      setBusy(true);
      setError(null);
      try {
        const res = await detectDefects({ file: blob, filename, source, confidence });
        setResult(res);
        await loadMetadata();
      } catch (err) {
        setAutoScan(false);
        setError(axios.isAxiosError(err) ? (err.response?.data?.detail ?? err.message) : 'Defect inspection failed.');
      } finally {
        inFlightRef.current = false;
        setBusy(false);
      }
    },
    [confidence, loadMetadata]
  );

  const handleInspectUpload = async () => {
    if (!file) {
      setError('Select a surface image to inspect.');
      return;
    }
    await inspectBlob(file, file.name, 'upload');
  };

  const handleCaptureFrame = useCallback(() => {
    const video = videoRef.current;
    if (!video || !cameraActive || inFlightRef.current) return;
    const canvas = document.createElement('canvas');
    canvas.width = video.videoWidth || 640;
    canvas.height = video.videoHeight || 480;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    canvas.toBlob(
      (blob) => {
        if (!blob) return;
        void inspectBlob(blob, `defect_webcam_${Date.now()}.jpg`, 'webcam');
      },
      'image/jpeg',
      0.9
    );
  }, [cameraActive, inspectBlob]);

  // Low-RAM-safe interval auto-scan (skips tick if previous frame is still running)
  useEffect(() => {
    if (!autoScan || !cameraActive) return;
    const id = window.setInterval(() => {
      handleCaptureFrame();
    }, 1500);
    return () => window.clearInterval(id);
  }, [autoScan, cameraActive, handleCaptureFrame]);

  const overlayUrl = resolveApiAssetUrl(result?.overlay_image_url ?? null);

  return (
    <div className="space-y-6">
      <section className="flex flex-col justify-between gap-4 border-b border-slate-800/80 pb-5 md:flex-row md:items-end">
        <div>
          <span className="font-mono text-xs text-cyan-400">MODULE 03 · PHASE 3</span>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight text-white sm:text-3xl">
            Visual Defect Detection
          </h1>
          <p className="mt-1 max-w-2xl text-sm text-slate-400">
            Live MacBook webcam or uploaded surface inspection using a lightweight normal-reference
            anomaly baseline (MVTec AD / AD 2 / KolektorSDD / custom) or custom defect YOLO weights.
          </p>
        </div>
        {modelInfo && (
          <StatusBadge
            variant={
              modelInfo.readiness === 'custom_yolo_ready'
                ? 'emerald'
                : modelInfo.readiness === 'anomaly_baseline_ready'
                  ? 'cyan'
                  : 'amber'
            }
          >
            {modelInfo.readiness === 'custom_yolo_ready'
              ? 'Custom Defect YOLO'
              : modelInfo.readiness === 'anomaly_baseline_ready'
                ? 'Anomaly Baseline Ready'
                : 'Model Not Trained'}
          </StatusBadge>
        )}
      </section>

      {modelInfo && (
        <div className="rounded-xl border border-amber-500/30 bg-amber-950/20 p-4 text-xs leading-relaxed text-amber-100">
          <div className="flex items-start gap-2.5">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
            <div className="space-y-1">
              <p className="font-medium">
                Active mode: <span className="font-mono">{modelInfo.active_model_name}</span>
              </p>
              <p className="text-amber-200/90">{modelInfo.dataset_note}</p>
              <p className="text-slate-300">{modelInfo.note}</p>
            </div>
          </div>
        </div>
      )}

      {error && (
        <div role="alert" className="rounded-xl border border-rose-500/40 bg-rose-950/30 p-4 text-sm text-rose-200">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <section className="surface-panel space-y-4 p-5 lg:col-span-5">
          {/* Upload / Live Webcam Mode Switch */}
          <div className="flex gap-2 rounded-lg border border-slate-800 bg-navy-900 p-1">
            <button
              id="defect-tab-upload"
              type="button"
              onClick={() => {
                stopCamera();
                setMode('upload');
              }}
              className={`flex-1 inline-flex items-center justify-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium transition ${
                mode === 'upload'
                  ? 'bg-cyan-500/15 text-cyan-200 border border-cyan-500/30'
                  : 'text-slate-400 hover:text-slate-200 border border-transparent'
              }`}
            >
              <ImagePlus className="h-3.5 w-3.5" />
              Image Upload
            </button>
            <button
              id="defect-tab-webcam"
              type="button"
              onClick={() => setMode('webcam')}
              className={`flex-1 inline-flex items-center justify-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium transition ${
                mode === 'webcam'
                  ? 'bg-cyan-500/15 text-cyan-200 border border-cyan-500/30'
                  : 'text-slate-400 hover:text-slate-200 border border-transparent'
              }`}
            >
              <Camera className="h-3.5 w-3.5" />
              Live Webcam
            </button>
          </div>

          {mode === 'upload' ? (
            <>
              <label
                htmlFor="defect-file-input"
                className="flex cursor-pointer flex-col items-center justify-center rounded-xl border border-dashed border-slate-700 bg-navy-900/50 px-4 py-8 text-center transition hover:border-cyan-500/60"
              >
                <ImagePlus className="h-7 w-7 text-cyan-400" />
                <span className="mt-2 text-sm font-medium text-slate-200">
                  {file ? file.name : 'Upload surface inspection image'}
                </span>
                <span className="mt-1 text-xs text-slate-400">JPEG, PNG, or WEBP (max 10 MB)</span>
                <input
                  id="defect-file-input"
                  type="file"
                  accept="image/jpeg,image/png,image/webp"
                  className="sr-only"
                  onChange={(e) => {
                    const picked = e.target.files?.[0] ?? null;
                    setFile(picked);
                    setResult(null);
                    setError(null);
                    if (previewUrl) URL.revokeObjectURL(previewUrl);
                    setPreviewUrl(picked ? URL.createObjectURL(picked) : null);
                  }}
                />
              </label>

              {previewUrl && (
                <img
                  src={previewUrl}
                  alt="Uploaded defect sample preview"
                  className="max-h-56 w-full rounded-lg border border-slate-800 bg-obsidian object-contain"
                />
              )}
            </>
          ) : (
            <div className="space-y-3">
              <div className="overflow-hidden rounded-xl border border-slate-800 bg-obsidian aspect-video flex items-center justify-center">
                <video
                  ref={videoRef}
                  autoPlay
                  playsInline
                  muted
                  className={`h-full w-full object-cover ${cameraActive ? 'block' : 'hidden'}`}
                />
                {!cameraActive && (
                  <div className="flex flex-col items-center gap-2 text-slate-500">
                    <CameraOff className="h-8 w-8" />
                    <span className="text-xs">Webcam stopped</span>
                  </div>
                )}
              </div>

              <div className="flex gap-2">
                {!cameraActive ? (
                  <button
                    id="btn-defect-start-cam"
                    type="button"
                    onClick={() => void startCamera()}
                    className="flex-1 inline-flex items-center justify-center gap-1.5 rounded-lg border border-slate-700 bg-navy-900 px-3 py-2 text-xs font-medium text-slate-100 hover:border-cyan-500/60"
                  >
                    <Camera className="h-4 w-4 text-cyan-400" />
                    Start Webcam
                  </button>
                ) : (
                  <button
                    id="btn-defect-stop-cam"
                    type="button"
                    onClick={stopCamera}
                    className="flex-1 inline-flex items-center justify-center gap-1.5 rounded-lg border border-rose-500/40 bg-rose-950/30 px-3 py-2 text-xs font-medium text-rose-200"
                  >
                    <CameraOff className="h-4 w-4" />
                    Stop Webcam
                  </button>
                )}
              </div>

              <label className="flex items-center gap-2 text-xs text-slate-300">
                <input
                  type="checkbox"
                  checked={autoScan}
                  disabled={!cameraActive}
                  onChange={(e) => setAutoScan(e.target.checked)}
                  className="accent-cyan-400"
                />
                Auto-inspect every 1.5s (low-RAM safe, skips overlapping frames)
              </label>
            </div>
          )}

          <div>
            <div className="flex justify-between text-xs">
              <label htmlFor="def-conf" className="font-medium text-slate-300">
                YOLO Confidence Threshold (when using best.pt)
              </label>
              <span className="font-mono text-cyan-300">{confidence.toFixed(2)}</span>
            </div>
            <input
              id="def-conf"
              type="range"
              min={0.05}
              max={0.95}
              step={0.05}
              value={confidence}
              onChange={(e) => setConfidence(Number(e.target.value))}
              className="mt-2 w-full accent-cyan-400"
            />
          </div>

          <button
            id="btn-inspect-defect"
            type="button"
            disabled={busy || (mode === 'upload' ? !file : !cameraActive)}
            onClick={() => void (mode === 'upload' ? handleInspectUpload() : handleCaptureFrame())}
            className="w-full inline-flex items-center justify-center gap-2 rounded-lg bg-cyan-500 px-4 py-2.5 text-sm font-semibold text-obsidian transition hover:bg-cyan-400 disabled:opacity-50"
          >
            {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <ScanEye className="h-4 w-4" />}
            {busy
              ? 'Inspecting Surface…'
              : mode === 'upload'
                ? 'Inspect for Surface Defects'
                : 'Capture & Inspect Frame'}
          </button>

          <p className="rounded-lg border border-slate-800 bg-obsidian p-2.5 font-mono text-[11px] text-slate-400">
            OpenCV + YOLO desktop live cam:
            <br />
            python scripts/live_cam_yolo.py --mode defects
          </p>
        </section>

        <section className="surface-panel space-y-4 p-5 lg:col-span-7">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300">
            Inspection Result
          </h2>

          {!result ? (
            <div className="flex min-h-[260px] flex-col items-center justify-center rounded-xl border border-slate-800 bg-obsidian/70 p-6 text-center text-sm text-slate-500">
              Upload an image or capture a live webcam frame to run defect/anomaly detection.
              Returns 503 honestly until a baseline or custom YOLO defect model is trained.
            </div>
          ) : (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800 bg-obsidian p-4">
                <div className="flex items-center gap-2.5">
                  {result.classification === 'normal' ? (
                    <CheckCircle2 className="h-5 w-5 text-emerald-400" />
                  ) : (
                    <AlertTriangle className="h-5 w-5 text-rose-400" />
                  )}
                  <span className="text-base font-semibold uppercase text-white">
                    {result.classification}
                  </span>
                  <StatusBadge
                    variant={
                      result.severity === 'none'
                        ? 'emerald'
                        : result.severity === 'low'
                          ? 'amber'
                          : 'rose'
                    }
                  >
                    Severity: {result.severity}
                  </StatusBadge>
                </div>
                <span className="font-mono text-xs text-cyan-300">
                  Score: {result.anomaly_score?.toFixed(3) ?? '—'} (thr: {result.threshold?.toFixed(3) ?? '—'}) · {result.inference_time_ms.toFixed(1)} ms
                </span>
              </div>

              {overlayUrl && (
                <img
                  src={overlayUrl}
                  alt="Defect localization heatmap or bounding box overlay"
                  className="max-h-72 w-full rounded-xl border border-slate-800 bg-obsidian object-contain"
                />
              )}

              <p className="text-xs text-slate-400">{result.disclaimer}</p>
            </div>
          )}
        </section>
      </div>

      {/* History */}
      <section className="surface-panel p-5">
        <div className="flex items-center gap-2">
          <History className="h-4 w-4 text-cyan-400" />
          <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300">
            Defect Inspection History ({history.length})
          </h2>
        </div>
        {history.length === 0 ? (
          <p className="mt-3 text-xs text-slate-500">No defect inspections recorded yet.</p>
        ) : (
          <div className="mt-3 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-800 text-slate-400">
                <tr>
                  <th className="py-2 pr-3 font-medium">ID</th>
                  <th className="py-2 pr-3 font-medium">Source</th>
                  <th className="py-2 pr-3 font-medium">Result</th>
                  <th className="py-2 pr-3 font-medium">Severity</th>
                  <th className="py-2 pr-3 font-medium">Score</th>
                  <th className="py-2 font-medium">Model</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 font-mono text-slate-300">
                {history.map((item) => (
                  <tr key={item.inspection_id} onClick={() => setResult(item)} className="cursor-pointer hover:bg-navy-900/60">
                    <td className="py-2 pr-3 text-cyan-300">{item.inspection_id}</td>
                    <td className="py-2 pr-3">{item.source}</td>
                    <td className="py-2 pr-3">{item.classification}</td>
                    <td className="py-2 pr-3">{item.severity}</td>
                    <td className="py-2 pr-3">{item.anomaly_score?.toFixed(3) ?? '—'}</td>
                    <td className="py-2 text-slate-400">{item.model_name}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
