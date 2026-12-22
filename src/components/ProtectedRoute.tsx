
import { useEffect, useState } from "react";
import { Navigate } from "react-router-dom";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

type ProtectedRouteProps = {
  children: React.ReactNode;
  allowedRole: "student" | "admin";
};

function ProtectedRoute({
  children,
  allowedRole,
}: ProtectedRouteProps) {
  const [status, setStatus] = useState<
    "loading" | "authorized" | "unauthorized" | "forbidden" | "error"
  >("loading");

  useEffect(() => {
    let cancelled = false;

    async function verifySession() {
      const token = sessionStorage.getItem("access_token");

      if (!token) {
        setStatus("unauthorized");
        return;
      }

      try {
        const response = await fetch(`${API_BASE_URL}/api/auth/me`, {
          method: "GET",
          headers: {
            Authorization: `Bearer ${token}`,
          },
        });

        if (!response.ok) {
          if (response.status === 401) {
            sessionStorage.removeItem("access_token");
            sessionStorage.removeItem("user");

            if (!cancelled) setStatus("unauthorized");
            return;
          }

          throw new Error("Unable to verify your account.");
        }

        const user = await response.json();

        sessionStorage.setItem("user", JSON.stringify(user));

        if (!cancelled) {
          setStatus(
            user.role === allowedRole ? "authorized" : "forbidden"
          );
        }
      } catch {
        if (!cancelled) setStatus("error");
      }
    }

    verifySession();

    return () => {
      cancelled = true;
    };
  }, [allowedRole]);

  if (status === "loading") {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <p className="text-slate-600">Verifying your account...</p>
      </div>
    );
  }

  if (status === "unauthorized") {
    return <Navigate to="/login" replace />;
  }

  if (status === "forbidden") {
    return <Navigate to="/unauthorized" replace />;
  }

  if (status === "error") {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <p className="text-red-600">
          Unable to verify your session. Please check your connection and try again.
        </p>
      </div>
    );
  }

  return <>{children}</>;
}

export default ProtectedRoute;
