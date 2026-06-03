import { useState, useEffect, useRef } from 'react';
import { Video, Square, Activity } from 'lucide-react';
import { Navbar } from '@/components/Navbar';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { toast } from 'sonner';

/**
 * Live component — responsive + stabilized labels
 * - MJPEG parsing -> draw frames to responsive <canvas> (contain fit)
 * - Stabilized exercise detection and stabilized camera feedback
 * - Count updates immediately
 */

export default function Live() {
  const [isActive, setIsActive] = useState(false);
  const [exercise, setExercise] = useState('Initializing...');
  const [count, setCount] = useState(0);
  const [feedback, setFeedback] = useState('Initializing...');
  const [loading, setLoading] = useState(false);

  const backendUrl = 'http://127.0.0.1:8081';

  // refs for streaming parser + canvas
  const canvasRef = useRef(null);
  const containerRef = useRef(null);
  const controllerRef = useRef(null);
  const readerRef = useRef(null);
  const streamClosedRef = useRef(false);
  const frameBlobUrlRef = useRef(null);
  const drawingRef = useRef(false);
  const resizeObsRef = useRef(null);
  const activeRef = useRef(false);

  useEffect(() => { activeRef.current = isActive; }, [isActive]);

  // ----- Canvas sizing helpers -----
  const resizeCanvasToDisplaySize = () => {
    const canvas = canvasRef.current;
    const container = containerRef.current;
    if (!canvas || !container) return;
    const dpr = window.devicePixelRatio || 1;
    const displayW = Math.max(1, Math.floor(container.clientWidth));
    const displayH = Math.max(1, Math.floor(container.clientHeight));
    if (canvas.width !== displayW * dpr || canvas.height !== displayH * dpr) {
      canvas.width = displayW * dpr;
      canvas.height = displayH * dpr;
      canvas.style.width = `${displayW}px`;
      canvas.style.height = `${displayH}px`;
      const ctx = canvas.getContext('2d');
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }
  };

  // draw frame to canvas with 'contain' (no cropping)
  const drawFrameToCanvas = (blob) => {
    const canvas = canvasRef.current;
    const container = containerRef.current;
    if (!canvas || !container) return;
    const ctx = canvas.getContext('2d');
    const img = new Image();
    const url = URL.createObjectURL(blob);

    if (frameBlobUrlRef.current) {
      try { URL.revokeObjectURL(frameBlobUrlRef.current); } catch (e) {}
    }
    frameBlobUrlRef.current = url;

    drawingRef.current = true;
    img.onload = () => {
      try {
        resizeCanvasToDisplaySize();

        const displayW = canvas.clientWidth;
        const displayH = canvas.clientHeight;
        const imgW = img.naturalWidth;
        const imgH = img.naturalHeight;

        if (displayW <= 0 || displayH <= 0 || imgW <= 0 || imgH <= 0) {
          drawingRef.current = false;
          try { URL.revokeObjectURL(url); } catch (e) {}
          return;
        }

        const ratio = Math.min(displayW / imgW, displayH / imgH);
        const drawW = Math.round(imgW * ratio);
        const drawH = Math.round(imgH * ratio);
        const offsetX = Math.round((displayW - drawW) / 2);
        const offsetY = Math.round((displayH - drawH) / 2);

        // clear full internal canvas (in device pixels)
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        // drawImage using canvas-space (ctx scaled by DPR already)
        ctx.drawImage(img, 0, 0, imgW, imgH, offsetX, offsetY, drawW, drawH);
      } catch (e) {
        console.warn('drawFrameToCanvas error', e);
      } finally {
        try { URL.revokeObjectURL(url); } catch (e) {}
        drawingRef.current = false;
      }
    };
    img.onerror = () => {
      try { URL.revokeObjectURL(url); } catch (e) {}
      drawingRef.current = false;
    };
    img.src = url;
  };

  // ----- MJPEG parsing & streaming -----
  const runLiveClassification = async () => {
    setLoading(true);
    const controller = new AbortController();
    controllerRef.current = controller;
    streamClosedRef.current = false;

    try {
      const res = await fetch(`${backendUrl}/live-feed/stream`, {
        method: 'GET',
        signal: controller.signal,
      });

      const contentType = res.headers.get('content-type') || '';
      if (contentType.includes('application/json')) {
        const json = await res.json();
        toast.error(json.message || 'Live stream returned JSON — cannot read frames.');
        setLoading(false);
        return;
      }

      if (!res.body) {
        toast.error('No stream body available from server.');
        setLoading(false);
        return;
      }

      setIsActive(true);
      toast.success('Live session started!');
      const reader = res.body.getReader();
      readerRef.current = reader;

      let buffer = new Uint8Array(0);
      const MAX_BUFFER = 2_000_000;
      const isStart = (arr, i) => arr[i] === 0xff && arr[i + 1] === 0xd8;
      const isEnd = (arr, i) => arr[i] === 0xff && arr[i + 1] === 0xd9;

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        if (!value) continue;

        const newBuf = new Uint8Array(buffer.length + value.length);
        newBuf.set(buffer, 0);
        newBuf.set(value, buffer.length);
        buffer = newBuf;

        if (buffer.length > MAX_BUFFER) {
          buffer = buffer.slice(buffer.length - MAX_BUFFER);
        }

        let startIdx = -1;
        for (let i = 0; i < buffer.length - 1; i++) {
          if (isStart(buffer, i)) { startIdx = i; break; }
        }
        if (startIdx === -1) continue;

        let endIdx = -1;
        for (let j = startIdx + 2; j < buffer.length - 1; j++) {
          if (isEnd(buffer, j)) { endIdx = j + 1; break; }
        }
        if (endIdx === -1) {
          if (startIdx > 0) buffer = buffer.slice(startIdx);
          continue;
        }

        // if drawing, drop frame to avoid backlog
        if (drawingRef.current) {
          buffer = buffer.slice(endIdx + 1);
          continue;
        }

        const jpegBytes = buffer.slice(startIdx, endIdx + 1);
        buffer = buffer.slice(endIdx + 1);

        try {
          const blob = new Blob([jpegBytes], { type: 'image/jpeg' });
          drawFrameToCanvas(blob);
        } catch (e) {
          console.warn('Failed to create blob/draw frame', e);
        }
      }
    } catch (err) {
      if (err && err.name === 'AbortError') {
        console.log('Stream aborted by user.');
      } else {
        console.error('runLiveClassification error:', err);
        toast.error('Live stream error. See console for details.');
      }
    } finally {
      setLoading(false);
      streamClosedRef.current = true;
      setTimeout(() => { if (streamClosedRef.current) setIsActive(false); }, 300);
    }
  };

  // ----- Start / Stop handlers -----
  const startSession = async () => {
    if (isActive) { toast('Already active.'); return; }

    // ensure canvas sized and observe container
    resizeCanvasToDisplaySize();
    try {
      if (containerRef.current && !resizeObsRef.current) {
        resizeObsRef.current = new ResizeObserver(() => { resizeCanvasToDisplaySize(); });
        resizeObsRef.current.observe(containerRef.current);
      }
    } catch (e) {
      // ResizeObserver may not be available — that's okay
    }

    try {
      await runLiveClassification();
    } catch (err) {
      console.error('startSession error:', err);
      toast.error('Failed to start live session.');
      setIsActive(false);
      setLoading(false);
    }
  };

  const stopSession = async () => {
    streamClosedRef.current = true;
    activeRef.current = false;

    try { if (controllerRef.current) controllerRef.current.abort(); } catch (e) {}
    try { if (readerRef.current) readerRef.current.cancel(); } catch (e) {}

    try {
      await fetch(`${backendUrl}/live-feed/stop`, { method: 'GET', keepalive: true });
    } catch (err) {
      console.warn('Error calling /live-feed/stop:', err);
    }

    if (frameBlobUrlRef.current) {
      try { URL.revokeObjectURL(frameBlobUrlRef.current); } catch (e) {}
      frameBlobUrlRef.current = null;
    }

    setIsActive(false);
    setVideoStateToStopped();
    toast.success(`Session ended! You completed ${count} reps.`);
  };

  const setVideoStateToStopped = () => {
    const canvas = canvasRef.current;
    if (canvas) {
      const ctx = canvas.getContext('2d');
      ctx.fillStyle = '#000';
      ctx.fillRect(0, 0, canvas.width, canvas.height);
    }
  };

  // ----- Poll live-feedback when active (stabilized exercise + feedback) -----
  useEffect(() => {
    if (!isActive) return;

    let canceled = false;
    // tuning knobs
    const POLL_INTERVAL_MS = 1000; // poll every 1s
    const STABILIZATION_COUNT = 3; // require 3 consistent readings

    // trackers for stabilization
    let lastDetectedWorkout = null;
    let workoutStableCount = 0;

    let lastDetectedFeedback = null;
    let feedbackStableCount = 0;

    const interval = setInterval(async () => {
      try {
        const res = await fetch(`${backendUrl}/live-feedback/`);
        if (!res.ok) return;
        const data = await res.json();
        if (canceled) return;

        // immediate updates:
        if (typeof data.count === 'number') setCount(data.count);

        // stabilize feedback (camera posture text)
        if (data.feedback) {
          const detected = data.feedback;
          if (detected === lastDetectedFeedback) {
            feedbackStableCount++;
            if (feedbackStableCount >= STABILIZATION_COUNT) {
              setFeedback(detected);
            }
          } else {
            lastDetectedFeedback = detected;
            feedbackStableCount = 1;
          }
        }

        // stabilize exercise/workout label
        if (data.workout) {
          const detected = data.workout;
          if (detected === lastDetectedWorkout) {
            workoutStableCount++;
            if (workoutStableCount >= STABILIZATION_COUNT) {
              setExercise(detected);
            }
          } else {
            lastDetectedWorkout = detected;
            workoutStableCount = 1;
          }
        }

      } catch (err) {
        console.error('Feedback fetch failed:', err);
      }
    }, POLL_INTERVAL_MS);

    return () => { canceled = true; clearInterval(interval); };
  }, [isActive]);

  // ----- cleanup on unmount -----
  useEffect(() => {
    return () => {
      try { if (controllerRef.current) controllerRef.current.abort(); } catch (e) {}
      try { if (readerRef.current) readerRef.current.cancel(); } catch (e) {}
      if (frameBlobUrlRef.current) {
        try { URL.revokeObjectURL(frameBlobUrlRef.current); } catch (e) {}
      }
      try {
        if (resizeObsRef.current && containerRef.current) {
          resizeObsRef.current.unobserve(containerRef.current);
        }
        resizeObsRef.current = null;
      } catch (e) {}
    };
  }, []);

  return (
    <div className="min-h-screen pb-20 bg-gradient-to-br from-gray-950 via-gray-900 to-black text-white">
      <Navbar />

      <div className="container mx-auto px-4 pt-24 max-w-6xl">
        <div className="mb-8 animate-fade-in">
          <h1 className="text-4xl font-bold mb-2">Live AI Session</h1>
          <p className="text-gray-400 text-lg">Real-time posture analysis and rep counting powered by AI</p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* 🎥 Live Video */}
          <div className="lg:col-span-2 space-y-6 animate-slide-up">
            <Card className="glass p-6 border-border/50">
              <div
                ref={containerRef}
                className="relative rounded-lg overflow-hidden bg-black aspect-video"
                style={{ minHeight: 240 }}
              >
                {!isActive ? (
                  <div className="absolute inset-0 flex items-center justify-center">
                    <div className="text-center">
                      <div className="w-20 h-20 rounded-2xl gradient-primary flex items-center justify-center glow-primary mx-auto mb-4">
                        <Video className="w-10 h-10 text-white" />
                      </div>
                      <p className="text-gray-400">Click "Start Live Session" to begin</p>
                    </div>
                  </div>
                ) : (
                  <canvas ref={canvasRef} className="w-full h-full block" aria-label="Live video feed" />
                )}

                {isActive && (
                  <div className="absolute top-4 right-4 flex items-center gap-2 glass px-4 py-2 rounded-full">
                    <div className="w-3 h-3 bg-red-500 rounded-full animate-pulse" />
                    <span className="text-sm font-medium">LIVE</span>
                  </div>
                )}
              </div>

              <div className="mt-6">
                {!isActive ? (
                  <Button
                    onClick={startSession}
                    className="w-full gradient-primary text-white font-semibold glow-primary"
                    size="lg"
                    disabled={loading}
                  >
                    <Video className="w-5 h-5 mr-2" />
                    {loading ? 'Starting...' : 'Start Live Session'}
                  </Button>
                ) : (
                  <Button onClick={stopSession} variant="destructive" className="w-full" size="lg">
                    <Square className="w-5 h-5 mr-2" />
                    Stop Session
                  </Button>
                )}
              </div>
            </Card>
          </div>

          {/* 🧠 Feedback */}
          <div className="space-y-6 animate-slide-up" style={{ animationDelay: '0.1s' }}>
            <Card className="glass p-6 border-border/50">
              <div className="flex items-center gap-3 mb-6">
                <div className="w-12 h-12 rounded-xl gradient-primary flex items-center justify-center">
                  <Activity className="w-6 h-6 text-white" />
                </div>
                <div>
                  <p className="text-sm text-gray-300">Exercise Detected</p>
                  <p className="text-xl font-bold text-white">{exercise}</p>
                </div>
              </div>

              <div className="space-y-4">
                <div className="glass p-4 rounded-lg border border-border/50">
                  <p className="text-sm text-gray-300 mb-1">Rep Count</p>
                  <p className="text-4xl font-bold text-primary">{count}</p>
                </div>

                <div className="glass p-4 rounded-lg border border-border/50">
                  <p className="text-sm text-gray-300 mb-2">Real-time Feedback</p>
                  <p className="text-gray-100 text-lg font-medium">{feedback}</p>
                </div>
              </div>
            </Card>
          </div>
        </div>
      </div>
    </div>
  );
}
