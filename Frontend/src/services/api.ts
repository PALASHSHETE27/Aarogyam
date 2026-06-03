// services/api.ts
export type ProcessResponse = {
  summary: {
    exercise: string;
    predicted_exercise: string;
    total_reps: number;
    last_feedback: string;
    frames_processed: number;
  };
  view_url: string;
  download_url: string;
  exercise?: string;
};

/**
 * Determine backend base URL in a safe, environment-agnostic way:
 * - First prefer an injected NEXT_PUBLIC_API_URL (build time) if available.
 * - Then prefer window.__NEXT_PUBLIC_API_URL (some setups expose it).
 * - Then fallback to current window origin (same host) or localhost.
 */
function getBackendBase(): string {
  try {
    if (typeof process !== 'undefined' && process.env && process.env.NEXT_PUBLIC_API_URL) {
      return String(process.env.NEXT_PUBLIC_API_URL).replace(/\/$/, '');
    }
  } catch (e) {}

  try {
    // allow window override if you manually set it
    // @ts-ignore
    if (typeof window !== 'undefined' && (window as any).__NEXT_PUBLIC_API_URL) {
      // @ts-ignore
      return String((window as any).__NEXT_PUBLIC_API_URL).replace(/\/$/, '');
    }
  } catch (e) {}

  // If the frontend origin is the dev server (e.g. :8080), assume backend runs on :8081
  if (typeof window !== 'undefined' && window.location && window.location.hostname === 'localhost') {
    // If the dev server runs on 8080, prefer backend at 8081
    if (window.location.port === '8080') {
      return 'http://127.0.0.1:8081';
    }
  }

  if (typeof window !== 'undefined' && window.location && window.location.origin) {
    return window.location.origin;
  }

  return 'http://127.0.0.1:8081';
}


const BACKEND = getBackendBase();

/**
 * processVideo(file, onProgress?)
 * - uploads the file to backend /process-video/
 * - calls onProgress(percent) as upload proceeds (0..100)
 * - returns parsed JSON response or throws Error with details
 */
export function processVideo(file: File, onProgress?: (pct: number) => void): Promise<ProcessResponse> {
  return new Promise((resolve, reject) => {
    const url = `${BACKEND}/process-video/`;
    const form = new FormData();
    form.append('file', file, file.name);

    const xhr = new XMLHttpRequest();
    xhr.open('POST', url, true);

    xhr.onreadystatechange = () => {
      if (xhr.readyState === 4) {
        const status = xhr.status;
        const text = xhr.responseText ?? '';
        if (status >= 200 && status < 300) {
          try {
            const json = JSON.parse(text);
            resolve(json as ProcessResponse);
          } catch (e) {
            reject(new Error(`Invalid JSON response from server: ${e}. Raw: ${text}`));
          }
        } else {
          // attach body text to error so you can inspect backend reason
          reject(new Error(`Upload failed with status ${status}. Response: ${text}`));
        }
      }
    };

    xhr.upload.onprogress = (event) => {
      if (!event.lengthComputable) return;
      const percentComplete = Math.round((event.loaded / event.total) * 100);
      if (onProgress) onProgress(percentComplete);
    };

    xhr.onerror = () => {
      reject(new Error('Network error during upload'));
    };

    xhr.send(form);
  });
}
