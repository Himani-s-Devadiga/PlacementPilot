const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

type ApiOptions = RequestInit & {
  skipAuthRefresh?: boolean;
};

function clearSession() {
  sessionStorage.removeItem("access_token");
  sessionStorage.removeItem("user");
}

async function refreshAccessToken(): Promise<string | null> {
  try {
    const response = await fetch(`${API_BASE_URL}/api/auth/refresh`, {
      method: "POST",
      credentials: "include",
    });

    if (!response.ok) {
      clearSession();
      return null;
    }

    const data = await response.json();

    if (!data.access_token) {
      clearSession();
      return null;
    }

    sessionStorage.setItem("access_token", data.access_token);

    return data.access_token;
  } catch {
    return null;
  }
}

export async function apiFetch(
  endpoint: string,
  options: ApiOptions = {},
): Promise<Response> {
  const { skipAuthRefresh = false, ...requestOptions } = options;

  const makeRequest = (token: string | null) => {
    const headers = new Headers(requestOptions.headers);

    if (token) {
      headers.set("Authorization", `Bearer ${token}`);
    }

    return fetch(`${API_BASE_URL}${endpoint}`, {
      ...requestOptions,
      headers,
      credentials: "include",
    });
  };

  const currentToken = sessionStorage.getItem("access_token");

  let response = await makeRequest(currentToken);

  if (
    response.status !== 401 ||
    skipAuthRefresh ||
    endpoint === "/api/auth/refresh"
  ) {
    return response;
  }

  const newToken = await refreshAccessToken();

  if (!newToken) {
    clearSession();
    window.location.assign("/login");
    return response;
  }

  response = await makeRequest(newToken);

  if (response.status === 401) {
    clearSession();
    window.location.assign("/login");
  }

  return response;
}
