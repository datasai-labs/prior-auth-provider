export type ApiError = {
  status: number;
  message: string;
  request_id?: string;
};

async function parseError(res: Response): Promise<ApiError> {
  let message = `Request failed with status ${res.status}`;
  let requestId: string | undefined;
  try {
    const body = await res.json();
    message =
      body?.detail?.error?.message ??
      body?.detail?.message ??
      body?.detail ??
      body?.message ??
      message;
    requestId = body?.request_id;
  } catch {
    // ignore parse failures
  }
  return { status: res.status, message, request_id: requestId };
}

export function toQuery(params: Record<string, unknown>): string {
  const sp = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value === null || value === undefined || value === "") return;
    if (Array.isArray(value)) {
      value.forEach((v) => sp.append(key, String(v)));
      return;
    }
    sp.set(key, String(value));
  });
  const query = sp.toString();
  return query ? `?${query}` : "";
}

export async function apiGet<T>(path: string, signal?: AbortSignal): Promise<T> {
  const res = await fetch(path, { signal });
  if (!res.ok) {
    throw await parseError(res);
  }
  return (await res.json()) as T;
}

export async function apiPost<T>(path: string, body: unknown, signal?: AbortSignal): Promise<T> {
  const res = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal
  });
  if (!res.ok) {
    throw await parseError(res);
  }
  return (await res.json()) as T;
}

export async function postFormData<T>(path: string, formData: FormData, signal?: AbortSignal): Promise<T> {
  const res = await fetch(path, { method: "POST", body: formData, signal });
  if (!res.ok) {
    throw await parseError(res);
  }
  return (await res.json()) as T;
}

export async function apiGetBlob(path: string, signal?: AbortSignal): Promise<Blob> {
  const res = await fetch(path, { signal });
  if (!res.ok) {
    throw await parseError(res);
  }
  return await res.blob();
}
