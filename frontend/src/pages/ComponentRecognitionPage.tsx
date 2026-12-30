import { useCallback, useEffect, useRef, useState } from 'react';
import axios from 'axios';
import {
  AlertTriangle,
  Camera,
  CameraOff,
  CheckCircle2,
  Cpu,
  History,
  ImagePlus,
  Loader2,
  ScanSearch,
} from 'lucide-react';
import { StatusBadge } from '../components/StatusBadge';
import {
  detectComponents,
  fetchComponentHistory,
  fetchComponentModelInfo,
  resolveApiAssetUrl,
} from '../services/api';
import type {
  ComponentDetectionResult,
  ComponentModelInfo,
} from '../types/components';

export function ComponentRecognitionPage() {
  const [modelInfo, setModelInfo] = useState<ComponentModelInfo | null>(null);
  const [history, setHistory] = useState<ComponentDetectionResult[]>([]);
  const [mode, setMode] = useState<'upload' | 'webcam'>('upload');
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [confidence, setConfidence] = useState(0.25);
  const [expectedCountsJson, setExpectedCountsJson] = useState('');
  const [result, setResult] = useState<ComponentDetectionResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const [cameraActive, setCameraActive] = useState(false);

  const loadMetadata = useCallback(async () => {
    try {
      const [info, hist] = await Promise.all([
        fetchComponentModelInfo(),
        fetchComponentHistory(15),
      ]);
      setModelInfo(info);
      setHistory(hist.results);
    } catch (err) {
      if (axios.isAxiosError(err)) {
        setError(err.response?.data?.detail ?? err.message);
      } else {
        setError('Could not load component recognition metadata from FastAPI.');
      }
    }
  }, []);

  useEffect(() => {
    void loadMetadata();
  }, [loadMetadata]);

  useEffect(() => {
    return () => {
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((track) => track.stop());
      }
    };
  }, []);

  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
    setCameraActive(false);
  };

  const startCamera = async () => {
    setError(null);
    if (!navigator.mediaDevices?.getUserMedia) {
      setError('Camera API is unavailable in this browser context. Use Image Upload instead.');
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

  const handleFileChange = (file: File | null) => {
    setSelectedFile(file);
    setResult(null);
    setError(null);
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setPreviewUrl(file ? URL.createObjectURL(file) : null);
  };

  const runDetection = async (blob: Blob, filename: string, source: 'upload' | 'webcam') => {
    setBusy(true);
    setError(null);
    try {
      const res = await detectComponents({
        file: blob,
        filename,
        source,
        confidence,
        expectedCountsJson,
      });
      setResult(res);
      await loadMetadata();
    } catch (err) {
      if (axios.isAxiosError(err)) {
        const detail = err.response?.data?.detail;
        setError(typeof detail === 'string' ? detail : err.message);
      } else {
        setError('Detection request failed.');
      }
    } finally {
      setBusy(false);
    }
  };

  const handleUploadDetect = async () => {
    if (!selectedFile) {
      setError('Select an image file first.');
      return;
    }
    await runDetection(selectedFile, selectedFile.name, 'upload');
  };

  const handleCaptureDetect = async () => {
    const video = videoRef.current;
    if (!video || !cameraActive) {
      setError('Start the webcam before capturing a frame.');
      return;
    }
    const canvas = document.createElement('canvas');
    canvas.width = video.videoWidth || 640;
    canvas.height = video.videoHeight || 480;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

    canvas.toBlob(
      (blob) => {
        if (!blob) {
          setError('Failed to encode webcam frame.');
          return;
        }
        void runDetection(blob, `webcam_${Date.now()}.jpg`, 'webcam');
      },
      'image/jpeg',
      0.92
    );
  };

  const annotatedUrl = resolveApiAssetUrl(result?.annotated_image_url ?? null);

  const readinessVariant =
    modelInfo?.readiness === 'custom_weights_ready'
      ? 'emerald'
      : modelInfo?.readiness === 'pretrained_coco_fallback_only'
        ? 'amber'
        : 'rose';

  const readinessLabel =
    modelInfo?.readiness === 'custom_weights_ready'
      ? 'Custom Automotive Model Ready'
      : modelInfo?.readiness === 'pretrained_coco_fallback_only'
        ? 'COCO Fallback Only'
        : 'CV Runtime Not Installed';

  return (
    <div className="space-y-6">
      <section className="flex flex-col justify-between gap-4 border-b border-slate-800/80 pb-5 md:flex-row md:items-end">
        <div>
          <span className="font-mono text-xs text-cyan-400">MODULE 01 · PHASE 2</span>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight text-white sm:text-3xl">
            AI Component Recognition
          </h1>
          <p className="mt-1 max-w-2xl text-sm text-slate-400">
            Detect and count automotive parts (nuts, bolts, screws, gears, engine components)
            via live MacBook webcam capture or image upload using lightweight YOLO.
          </p>
        </div>
        {modelInfo && (
          <StatusBadge variant={readinessVariant}>{readinessLabel}</StatusBadge>
        )}
      </section>

      {/* Honest Model Status Notice */}
      {modelInfo && (
        <div
          className={`rounded-xl border p-4 text-xs leading-relaxed ${
            modelInfo.custom_weights_present
              ? 'border-emerald-500/30 bg-emerald-950/20 text-emerald-200'
              : 'border-amber-500/30 bg-amber-950/20 text-amber-100'
          }`}
        >
          <div className="flex items-start gap-2.5">
            {modelInfo.custom_weights_present ? (
              <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
            ) : (
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
            )}
            <div className="space-y-1">
              <p className="font-medium">
                Active weights: <span className="font-mono">{modelInfo.active_model_name}</span>
                {' · '}
                Expected custom path: <span className="font-mono">{modelInfo.custom_weights_path}</span>
              </p>
              <p className="text-slate-300">{modelInfo.note}</p>
            </div>
          </div>
        </div>
      )}

      {error && (
        <div
          role="alert"
          className="rounded-xl border border-rose-500/40 bg-rose-950/30 p-4 text-sm text-rose-200"
        >
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Left: Capture / Upload Controls */}
        <section className="surface-panel space-y-5 p-5 lg:col-span-5">
          <div className="flex gap-2 rounded-lg border border-slate-800 bg-navy-900 p-1">
            <button
              id="tab-upload-mode"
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
              id="tab-webcam-mode"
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
            <div className="space-y-3">
              <label
                htmlFor="component-image-input"
                className="flex cursor-pointer flex-col items-center justify-center rounded-xl border border-dashed border-slate-700 bg-navy-900/50 px-4 py-8 text-center transition hover:border-cyan-500/60"
              >
                <ImagePlus className="h-7 w-7 text-cyan-400" />
                <span className="mt-2 text-sm font-medium text-slate-200">
                  {selectedFile ? selectedFile.name : 'Choose automotive part image'}
                </span>
                <span className="mt-1 text-xs text-slate-400">
                  JPEG, PNG, or WEBP (max 10 MB)
                </span>
                <input
                  id="component-image-input"
                  type="file"
                  accept="image/jpeg,image/png,image/webp"
                  className="sr-only"
                  onChange={(e) => handleFileChange(e.target.files?.[0] ?? null)}
                />
              </label>

              {previewUrl && (
                <img
                  src={previewUrl}
                  alt="Selected input preview"
                  className="max-h-56 w-full rounded-lg border border-slate-800 object-contain bg-obsidian"
                />
              )}
            </div>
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
                    id="btn-start-camera"
                    type="button"
                    onClick={() => void startCamera()}
                    className="flex-1 inline-flex items-center justify-center gap-1.5 rounded-lg border border-slate-700 bg-navy-900 px-3 py-2 text-xs font-medium text-slate-100 hover:border-cyan-500/60"
                  >
                    <Camera className="h-4 w-4 text-cyan-400" />
                    Start Webcam
                  </button>
                ) : (
                  <button
                    id="btn-stop-camera"
                    type="button"
                    onClick={stopCamera}
                    className="flex-1 inline-flex items-center justify-center gap-1.5 rounded-lg border border-rose-500/40 bg-rose-950/30 px-3 py-2 text-xs font-medium text-rose-200"
                  >
                    <CameraOff className="h-4 w-4" />
                    Stop Webcam
                  </button>
                )}
              </div>
            </div>
          )}

          {/* Confidence & Optional Missing-Component Check */}
          <div className="space-y-4 border-t border-slate-800/80 pt-4">
            <div>
              <div className="flex items-center justify-between text-xs">
                <label htmlFor="conf-slider" className="font-medium text-slate-300">
                  Confidence Threshold
                </label>
                <span className="font-mono text-cyan-300">{confidence.toFixed(2)}</span>
              </div>
              <input
                id="conf-slider"
                type="range"
                min={0.05}
                max={0.95}
                step={0.05}
                value={confidence}
                onChange={(e) => setConfidence(Number(e.target.value))}
                className="mt-2 w-full accent-cyan-400"
              />
            </div>

            <div>
              <label htmlFor="expected-counts" className="block text-xs font-medium text-slate-300">
                Expected Component Counts (optional JSON)
              </label>
              <input
                id="expected-counts"
                type="text"
                value={expectedCountsJson}
                onChange={(e) => setExpectedCountsJson(e.target.value)}
                placeholder='{"bolt": 4, "nut": 4}'
                className="mt-1.5 w-full rounded-lg border border-slate-700 bg-obsidian px-3 py-2 font-mono text-xs text-slate-200 placeholder:text-slate-600 focus:border-cyan-500 focus:outline-none"
              />
            </div>

            <button
              id="btn-run-detection"
              type="button"
              disabled={busy || (mode === 'upload' ? !selectedFile : !cameraActive)}
              onClick={() =>
                void (mode === 'upload' ? handleUploadDetect() : handleCaptureDetect())
              }
              className="w-full inline-flex items-center justify-center gap-2 rounded-lg bg-cyan-500 px-4 py-2.5 text-sm font-semibold text-obsidian transition hover:bg-cyan-400 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {busy ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <ScanSearch className="h-4 w-4" />
              )}
              {busy
                ? 'Running YOLO Inference…'
                : mode === 'upload'
                  ? 'Detect Components'
                  : 'Capture & Detect Frame'}
            </button>
          </div>
        </section>

        {/* Right: Annotated Results */}
        <section className="surface-panel space-y-4 p-5 lg:col-span-7">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300">
              Detection Output
            </h2>
            {result && (
              <span className="inline-flex items-center gap-1.5 font-mono text-xs text-cyan-300">
                <Cpu className="h-3.5 w-3.5" />
                {result.inference_time_ms.toFixed(1)} ms · {result.total_detected} object(s)
              </span>
            )}
          </div>

          {!result ? (
            <div className="flex min-h-[300px] flex-col items-center justify-center rounded-xl border border-slate-800 bg-obsidian/70 p-6 text-center text-sm text-slate-500">
              <ScanSearch className="h-8 w-8 text-slate-600" />
              <p className="mt-2">Upload an image or capture a webcam frame to run real YOLO inference.</p>
              <p className="mt-1 text-xs text-slate-600">
                No mock boxes or fabricated accuracy figures are displayed.
              </p>
            </div>
          ) : (
            <div className="space-y-4">
              {result.warning && (
                <div className="rounded-lg border border-amber-500/30 bg-amber-950/25 px-3 py-2 text-xs text-amber-200">
                  {result.warning}
                </div>
              )}

              {annotatedUrl && (
                <img
                  src={annotatedUrl}
                  alt="Annotated detection output"
                  className="max-h-80 w-full rounded-xl border border-slate-800 bg-obsidian object-contain"
                />
              )}

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div className="surface-subtle p-3">
                  <p className="text-xs font-medium text-slate-400">Detected Counts</p>
                  {Object.keys(result.counts).length === 0 ? (
                    <p className="mt-1 text-xs text-slate-500">No objects above threshold.</p>
                  ) : (
                    <ul className="mt-2 space-y-1 text-xs">
                      {Object.entries(result.counts).map(([label, count]) => (
                        <li key={label} className="flex justify-between font-mono text-slate-200">
                          <span>{label}</span>
                          <span className="text-cyan-300">{count}</span>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>

                <div className="surface-subtle p-3">
                  <p className="text-xs font-medium text-slate-400">Missing Components Check</p>
                  {!result.expected_counts ? (
                    <p className="mt-1 text-xs text-slate-500">No expected counts provided.</p>
                  ) : result.missing_components.length === 0 ? (
                    <p className="mt-1 text-xs text-emerald-300">All expected counts satisfied.</p>
                  ) : (
                    <ul className="mt-2 space-y-1 text-xs text-rose-300 font-mono">
                      {result.missing_components.map((item) => (
                        <li key={item.label}>
                          {item.label}: missing {item.missing} ({item.detected}/{item.expected})
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              </div>

              {result.detections.length > 0 && (
                <div className="overflow-x-auto rounded-lg border border-slate-800">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-navy-900 text-slate-400">
                      <tr>
                        <th className="px-3 py-2 font-medium">Class</th>
                        <th className="px-3 py-2 font-medium">Confidence</th>
                        <th className="px-3 py-2 font-medium">Bounding Box (x1, y1, x2, y2)</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/80 font-mono text-slate-200">
                      {result.detections.map((d, idx) => (
                        <tr key={`${d.label}-${idx}`}>
                          <td className="px-3 py-2">{d.label}</td>
                          <td className="px-3 py-2 text-cyan-300">{(d.confidence * 100).toFixed(1)}%</td>
                          <td className="px-3 py-2 text-slate-400">[{d.bbox_xyxy.join(', ')}]</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}
        </section>
      </div>

      {/* Detection History */}
      <section className="surface-panel p-5">
        <div className="flex items-center gap-2">
          <History className="h-4 w-4 text-cyan-400" />
          <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300">
            Detection History ({history.length})
          </h2>
        </div>
        {history.length === 0 ? (
          <p className="mt-3 text-xs text-slate-500">
            No detections logged yet. Stored locally in JSONL until PostgreSQL is connected in Phase 5.
          </p>
        ) : (
          <div className="mt-3 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-800 text-slate-400">
                <tr>
                  <th className="py-2 pr-3 font-medium">ID</th>
                  <th className="py-2 pr-3 font-medium">Source</th>
                  <th className="py-2 pr-3 font-medium">Objects</th>
                  <th className="py-2 pr-3 font-medium">Model</th>
                  <th className="py-2 font-medium">Time</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 font-mono text-slate-300">
                {history.map((item) => (
                  <tr
                    key={item.detection_id}
                    onClick={() => setResult(item)}
                    className="cursor-pointer transition hover:bg-navy-900/60"
                  >
                    <td className="py-2 pr-3 text-cyan-300">{item.detection_id}</td>
                    <td className="py-2 pr-3">{item.source}</td>
                    <td className="py-2 pr-3">{item.total_detected}</td>
                    <td className="py-2 pr-3 text-slate-400">{item.model_name}</td>
                    <td className="py-2 text-slate-500">{item.inference_time_ms.toFixed(1)} ms</td>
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
