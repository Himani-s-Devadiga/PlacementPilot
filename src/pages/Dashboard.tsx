import { useState } from "react";
import { useNavigate } from "react-router-dom";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

function Dashboard() {
  const navigate = useNavigate();
  const [isLoggingOut, setIsLoggingOut] = useState(false);

  const storedUser = sessionStorage.getItem("user");

  const user = storedUser ? JSON.parse(storedUser) : null;

  async function handleLogout() {
    setIsLoggingOut(true);

    try {
      await fetch(`${API_BASE_URL}/api/auth/logout`, {
        method: "POST",
        credentials: "include",
      });
    } catch (error) {
      console.error("Logout request failed:", error);
    } finally {
      sessionStorage.removeItem("access_token");
      sessionStorage.removeItem("user");
      navigate("/login", { replace: true });
    }
  }

  return (
    <div className="min-h-screen bg-slate-100">
      <header className="flex items-center justify-between bg-white px-6 py-5 shadow-sm">
        <h1 className="text-2xl font-bold text-indigo-700">PlacementPilot</h1>

        <button
          onClick={handleLogout}
          disabled={isLoggingOut}
          className="rounded-lg bg-red-500 px-5 py-2 font-semibold text-white hover:bg-red-600 disabled:opacity-60"
        >
          {isLoggingOut ? "Logging out..." : "Logout"}
        </button>
      </header>

      <main className="mx-auto max-w-6xl px-6 py-10">
        <section className="rounded-2xl bg-white p-8 shadow-sm">
          <p className="text-sm font-medium text-indigo-600">
            STUDENT DASHBOARD
          </p>

          <h2 className="mt-3 text-3xl font-bold text-slate-800">
            Welcome, {user?.full_name || "Student"}!
          </h2>

          <p className="mt-3 text-slate-500">
            Your placement preparation journey starts here.
          </p>

          <div className="mt-6 border-t border-slate-200 pt-5">
            <h3 className="font-semibold text-slate-800">
              Account Information
            </h3>

            <p className="mt-3 text-sm text-slate-600">
              <strong>Name:</strong> {user?.full_name || "Not available"}
            </p>

            <p className="mt-2 text-sm text-slate-600">
              <strong>Email:</strong> {user?.email || "Not available"}
            </p>

            <p className="mt-2 text-sm text-slate-600">
              <strong>Role:</strong> {user?.role || "Student"}
            </p>
          </div>
        </section>

        <section className="mt-8 grid gap-6 md:grid-cols-3">
          <div
            onClick={() => navigate("/profile")}
            role="button"
            tabIndex={0}
            onKeyDown={(event) => {
              if (event.key === "Enter" || event.key === " ") {
                event.preventDefault();
                navigate("/profile");
              }
            }}
            className="cursor-pointer rounded-xl bg-white p-6 shadow-sm transition hover:-translate-y-1 hover:shadow-md"
          >
            <h3 className="font-semibold text-slate-800">My Profile</h3>
            <p className="mt-2 text-sm text-slate-500">
              View and manage your student information.
            </p>
            <p className="mt-4 text-sm font-semibold text-indigo-600">
              Complete your profile →
            </p>
          </div>

          <div className="rounded-xl bg-white p-6 shadow-sm">
            <h3 className="font-semibold text-slate-800">Assessments</h3>
            <p className="mt-2 text-sm text-slate-500">
              Prepare for placement assessments.
            </p>
          </div>

          <div className="rounded-xl bg-white p-6 shadow-sm">
            <h3 className="font-semibold text-slate-800">Progress</h3>
            <p className="mt-2 text-sm text-slate-500">
              Track your placement preparation progress.
            </p>
          </div>
        </section>
      </main>
    </div>
  );
}

export default Dashboard;
