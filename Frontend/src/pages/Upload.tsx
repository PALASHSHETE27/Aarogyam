import { useState, useCallback, useEffect } from 'react';
import { Upload as UploadIcon, X, Play, Download, Loader2 } from 'lucide-react';
import { Navbar } from '@/components/Navbar';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { processVideo } from '@/services/api';
import { toast } from 'sonner';

interface ProcessResult {
  summary: {
    total_reps: number;
    last_feedback: string;
    frames_processed: number;
  };
  download_url: string;
  view_url: string;
  exercise?: string;
}

export default function Upload() {
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null); // local preview before upload
  const [processing, setProcessing] = useState(false);
  const [result, setResult] = useState<ProcessResult | null>(null);
  const [dragActive, setDragActive] = useState(false);
  const [uploadProgress, setUploadProgress] = useState<number | null>(null);
  const [processedVideoUrl, setProcessedVideoUrl] = useState<string | null>(null);

  const handleDrag = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  }, []);

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);

    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFile(e.dataTransfer.files[0]);
    }
  }, []);

  const handleFile = (selectedFile: File) => {
    const validTypes = ['video/mp4', 'video/quicktime', 'video/avi', 'video/mov'];
    // some browsers mark MOV as video/quicktime
    if (!validTypes.includes(selectedFile.type)) {
      toast.error('Please upload a valid video file (MP4, MOV, or AVI)');
      return;
    }

    setFile(selectedFile);
    setResult(null);
    setProcessedVideoUrl(null);
    setUploadProgress(null);

    const url = URL.createObjectURL(selectedFile);
    setPreview(url);
  };

  const handleFileInput = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      handleFile(e.target.files[0]);
    }
  };

  // Upload + process
  const handleProcess = async () => {
    if (!file) return;

    setProcessing(true);
    setUploadProgress(0);

    try {
      // processVideo performs network upload and returns a JSON shape
      const response = await processVideo(file, (progress) => {
        // progress callback receives number 0..100
        setUploadProgress(progress);
      });

      // normalize exercise field: backend returns the predicted label inside `summary`
      const exerciseFromResponse =
        response.exercise ??
        response.summary?.predicted_exercise ??
        response.summary?.exercise ??
        undefined;

      const processed: ProcessResult = {
        summary: response.summary,
        view_url: response.view_url,
        download_url: response.download_url,
        exercise: exerciseFromResponse,
      };

      setResult(processed);

      // show processed video inline
      setProcessedVideoUrl(processed.view_url);

      toast.success('Video processed successfully!');
    } catch (error) {
      console.error('Processing error:', error);
      toast.error('Failed to process video. Please try again.');
    } finally {
      setProcessing(false);
      setUploadProgress(null);
    }
  };

  const handleReset = () => {
    setFile(null);
    setPreview(null);
    setResult(null);
    setProcessedVideoUrl(null);
    setUploadProgress(null);
    if (preview) {
      URL.revokeObjectURL(preview);
    }
  };

  // cleanup object URL on unmount
  useEffect(() => {
    return () => {
      if (preview) URL.revokeObjectURL(preview);
    };
  }, [preview]);

  return (
    <div className="min-h-screen pb-20 bg-gradient-to-br from-gray-950 via-gray-900 to-black text-white">
      <Navbar />
      
      <div className="container mx-auto px-4 pt-24 max-w-4xl">
        <div className="mb-8 animate-fade-in">
          <h1 className="text-4xl font-bold mb-2 text-white">Upload Workout Video</h1>
          <p className="text-gray-400 text-lg">
            Let Aarogyam AI analyze your exercise form and count your reps
          </p>
        </div>

        {!file ? (
          <Card
            className={`glass p-12 border-2 border-dashed ${
              dragActive ? 'border-primary glow-primary' : 'border-border/50'
            } transition-all duration-300 animate-slide-up cursor-pointer text-gray-100`}
            onDragEnter={handleDrag}
            onDragLeave={handleDrag}
            onDragOver={handleDrag}
            onDrop={handleDrop}
            onClick={() => document.getElementById('file-input')?.click()}
          >
            <div className="flex flex-col items-center gap-4">
              <div className="w-20 h-20 rounded-2xl gradient-primary flex items-center justify-center glow-primary">
                <UploadIcon className="w-10 h-10 text-white" />
              </div>
              <div className="text-center">
                <h3 className="text-xl font-semibold mb-2 text-white">Drop your workout video here</h3>
                <p className="text-gray-300">or click to browse</p>
                <p className="text-sm text-gray-400 mt-2">Supports MP4, MOV, and AVI</p>
              </div>
              <input
                id="file-input"
                type="file"
                accept="video/mp4,video/mov,video/avi,video/quicktime"
                onChange={handleFileInput}
                className="hidden"
              />
            </div>
          </Card>
        ) : (
          <div className="space-y-6 animate-slide-up">
            <Card className="glass p-6 border-border/50 text-gray-100">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-xl font-semibold text-white">Selected Video</h3>
                <div className="flex items-center gap-2">
                  <Button variant="ghost" size="sm" onClick={handleReset}>
                    <X className="w-4 h-4 text-white" />
                  </Button>
                </div>
              </div>
              
              {preview && (
                <video
                  src={preview}
                  controls
                  className="w-full rounded-lg mb-4"
                  style={{ maxHeight: '400px' }}
                />
              )}
              
              <p className="text-sm text-gray-300 mb-4">{file.name}</p>

              {uploadProgress !== null && (
                <div className="mb-4">
                  <div className="text-sm text-gray-300 mb-1">Upload progress</div>
                  <div className="w-full bg-border/20 rounded-full h-3 overflow-hidden">
                    <div
                      className="h-full gradient-primary"
                      style={{ width: `${uploadProgress}%` }}
                    />
                  </div>
                </div>
              )}
              
              {!result && (
                <Button
                  onClick={handleProcess}
                  disabled={processing}
                  className="w-full gradient-primary text-white font-semibold glow-primary"
                >
                  {processing ? (
                    <>
                      <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                      Analyzing with Aarogyam AI...
                    </>
                  ) : (
                    <>
                      <Play className="w-4 h-4 mr-2" />
                      Process Video
                    </>
                  )}
                </Button>
              )}
            </Card>

            {result && (
              <>
                <Card className="glass p-6 border-border/50 animate-fade-in text-gray-100">
                  <h3 className="text-2xl font-bold mb-6 text-white bg-clip-text">
                    Analysis Results
                  </h3>
                  
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
                    <div className="glass p-4 rounded-lg border border-border/50">
                      <p className="text-sm text-gray-300 mb-1">Exercise</p>
                      <p className="text-2xl font-bold text-white">{result.exercise ?? 'Detected by model'}</p>
                    </div>
                    <div className="glass p-4 rounded-lg border border-border/50">
                      <p className="text-sm text-gray-300 mb-1">Total Reps</p>
                      <p className="text-2xl font-bold text-white">{result.summary.total_reps}</p>
                    </div>
                    <div className="glass p-4 rounded-lg border border-border/50">
                      <p className="text-sm text-gray-300 mb-1">Frames</p>
                      <p className="text-2xl font-bold text-white">{result.summary.frames_processed}</p>
                    </div>
                  </div>

                  <div className="glass p-4 rounded-lg border border-border/50 mb-6">
                    <p className="text-sm text-gray-300 mb-2">Posture Feedback</p>
                    <p className="text-gray-100">{result.summary.last_feedback}</p>
                  </div>

                  <div className="flex gap-4">
                    <Button
                      onClick={() => {
                        if (processedVideoUrl) window.open(processedVideoUrl, '_blank');
                      }}
                      className="flex-1 gradient-primary text-white font-semibold"
                    >
                      <Play className="w-4 h-4 mr-2" />
                      Open Processed Video
                    </Button>
                    <Button
                      onClick={() => {
                        window.open(result.download_url, '_blank');
                      }}
                      className="flex-1 gradient-accent text-white font-semibold"
                    >
                      <Download className="w-4 h-4 mr-2" />
                      Download Video
                    </Button>
                  </div>
                </Card>

                {/* Processed video renderer (bottom) */}
                <Card className="glass p-6 border-border/50 animate-fade-in text-gray-100">
                  <h3 className="text-xl font-semibold mb-4 text-white">Processed Video</h3>
                  {processedVideoUrl ? (
                    <video
                      src={processedVideoUrl}
                      controls
                      className="w-full rounded-lg"
                      style={{ maxHeight: '560px' }}
                    />
                  ) : (
                    <p className="text-gray-400">Processed video link not available.</p>
                  )}
                </Card>
              </>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
