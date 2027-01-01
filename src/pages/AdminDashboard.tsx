import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

type StoredAdmin = {
  id?: string;
  full_name?: string;
  email?: string;
};

type AdminUser = {
  id: string;
  full_name: string;
  email: string;
  role: string;
  is_verified: boolean;
  is_active: boolean;
  created_at: string;
};

type AdminStatistics = {
  total_users: number;
  total_students: number;
  total_admins: number;
  active_users: number;
};

function readStoredAdmin(): StoredAdmin | null {
  const storedUser = sessionStorage.getItem("user");

  if (!storedUser) {
    return null;
  }

  try {
    const parsed: unknown = JSON.parse(storedUser);

    if (!parsed || typeof parsed !== "object") {
      return null;
    }

    return parsed as StoredAdmin;
  } catch {
    return null;
  }
}

function isOwnAccount(account: AdminUser, currentAdmin: StoredAdmin | null) {
  if (!currentAdmin) {
    return false;
  }

  if (currentAdmin.id) {
    return account.id === currentAdmin.id;
  }

  return account.email === currentAdmin.email;
}

function getErrorMessage(data: unknown, fallback: string) {
  if (
    data &&
    typeof data === "object" &&
    "detail" in data &&
    typeof data.detail === "string"
  ) {
    return data.detail;
  }

  return fallback;
}

function formatRole(role: string) {
  if (!role) {
    return "Unknown";
  }

  return role.charAt(0).toUpperCase() + role.slice(1);
}

function formatRegistrationDate(value: string) {
  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return "Not available";
  }

  return date.toLocaleDateString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
}

function AdminDashboard() {
  const navigate = useNavigate();

  const [isLoggingOut, setIsLoggingOut] = useState(false);

  // User management
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [isLoadingUsers, setIsLoadingUsers] = useState(true);
  const [loadError, setLoadError] = useState("");

  // Platform statistics
  const [statistics, setStatistics] = useState<AdminStatistics | null>(null);
  const [isLoadingStatistics, setIsLoadingStatistics] = useState(true);
  const [statisticsError, setStatisticsError] = useState("");

  // Account actions
  const [actionError, setActionError] = useState("");
  const [successMessage, setSuccessMessage] = useState("");
  const [pendingUserId, setPendingUserId] = useState<string | null>(null);
  const [confirmUser, setConfirmUser] = useState<AdminUser | null>(null);
  const [usersRequestId, setUsersRequestId] = useState(0);

  const currentAdmin = readStoredAdmin();

  function clearSessionAndRedirect() {
    sessionStorage.removeItem("access_token");
    sessionStorage.removeItem("user");
    navigate("/login", { replace: true });
  }

  // Load all users
  useEffect(() => {
    let cancelled = false;

    async function loadUsers() {
      const token = sessionStorage.getItem("access_token");

      if (!token) {
        if (!cancelled) {
          sessionStorage.removeItem("access_token");
          sessionStorage.removeItem("user");
          navigate("/login", { replace: true });
        }
        return;
      }

      try {
        const response = await fetch(`${API_BASE_URL}/api/admin/users`, {
          method: "GET",
          headers: {
            Authorization: `Bearer ${token}`,
          },
        });

        const data: unknown = await response.json().catch(() => null);

        if (cancelled) {
          return;
        }

        if (response.status === 401) {
          sessionStorage.removeItem("access_token");
          sessionStorage.removeItem("user");
          navigate("/login", { replace: true });
          return;
        }

        if (!response.ok || !Array.isArray(data)) {
          throw new Error(
            getErrorMessage(data, "Unable to load users. Please try again."),
          );
        }

        setUsers(data as AdminUser[]);
        setLoadError("");
      } catch (error) {
        if (!cancelled) {
          setLoadError(
            error instanceof Error
              ? error.message
              : "Unable to connect to the server. Please try again.",
          );
        }
      } finally {
        if (!cancelled) {
          setIsLoadingUsers(false);
        }
      }
    }

    void loadUsers();

    return () => {
      cancelled = true;
    };
  }, [usersRequestId, navigate]);

  // Load platform statistics
  useEffect(() => {
    let cancelled = false;

    async function loadStatistics() {
      const token = sessionStorage.getItem("access_token");

      if (!token) {
        if (!cancelled) {
          clearSessionAndRedirect();
        }
        return;
      }

      try {
        const response = await fetch(`${API_BASE_URL}/api/admin/statistics`, {
          method: "GET",
          headers: {
            Authorization: `Bearer ${token}`,
          },
        });

        const data: unknown = await response.json().catch(() => null);

        if (cancelled) {
          return;
        }

        if (response.status === 401) {
          clearSessionAndRedirect();
          return;
        }

        if (!response.ok || !data || typeof data !== "object") {
          throw new Error(
            getErrorMessage(data, "Unable to load platform statistics."),
          );
        }

        const result = data as AdminStatistics;

        if (
          typeof result.total_users !== "number" ||
          typeof result.total_students !== "number" ||
          typeof result.total_admins !== "number" ||
          typeof result.active_users !== "number"
        ) {
          throw new Error("Invalid statistics response from server.");
        }

        setStatistics(result);
        setStatisticsError("");
      } catch (error) {
        if (!cancelled) {
          setStatisticsError(
            error instanceof Error
              ? error.message
              : "Unable to load platform statistics.",
          );
        }
      } finally {
        if (!cancelled) {
          setIsLoadingStatistics(false);
        }
      }
    }

    void loadStatistics();

    return () => {
      cancelled = true;
    };
  }, [navigate]);

  // Close confirmation dialog using Escape
  useEffect(() => {
    if (!confirmUser) {
      return;
    }

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape" && !pendingUserId) {
        setConfirmUser(null);
      }
    }

    window.addEventListener("keydown", handleKeyDown);

    return () => {
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, [confirmUser, pendingUserId]);

  // Logout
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

  // Activate or deactivate an account
  async function updateAccountStatus(account: AdminUser, isActive: boolean) {
    if (!isActive && isOwnAccount(account, readStoredAdmin())) {
      setActionError("You cannot deactivate your own account.");
      setSuccessMessage("");
      setConfirmUser(null);
      return;
    }

    const token = sessionStorage.getItem("access_token");

    if (!token) {
      clearSessionAndRedirect();
      return;
    }

    setPendingUserId(account.id);
    setActionError("");
    setSuccessMessage("");

    try {
      const response = await fetch(
        `${API_BASE_URL}/api/admin/users/${account.id}/status`,
        {
          method: "PATCH",
          headers: {
            Authorization: `Bearer ${token}`,
            "Content-Type": "application/json",
          },
          body: JSON.stringify({ is_active: isActive }),
        },
      );

      const data: unknown = await response.json().catch(() => null);

      if (response.status === 401) {
        clearSessionAndRedirect();
        return;
      }

      if (!response.ok) {
        throw new Error(
          getErrorMessage(
            data,
            "Unable to update this account. Please try again.",
          ),
        );
      }

      const updatedUser = data as AdminUser;

      setUsers((currentUsers) =>
        currentUsers.map((item) =>
          item.id === updatedUser.id ? updatedUser : item,
        ),
      );

      setSuccessMessage(
        isActive
          ? `${updatedUser.full_name}'s account was activated.`
          : `${updatedUser.full_name}'s account was deactivated.`,
      );

      // Refresh statistics after changing account status
      setStatistics((current) =>
        current
          ? {
              ...current,
              active_users: current.active_users + (isActive ? 1 : -1),
            }
          : current,
      );

      setConfirmUser(null);
    } catch (error) {
      setActionError(
        error instanceof Error
          ? error.message
          : "Unable to connect to the server. Please try again.",
      );
    } finally {
      setPendingUserId(null);
    }
  }

  function requestDeactivation(account: AdminUser) {
    if (isOwnAccount(account, readStoredAdmin())) {
      setActionError("You cannot deactivate your own account.");
      setSuccessMessage("");
      return;
    }

    setActionError("");
    setConfirmUser(account);
  }

  return (
    <div className="min-h-screen bg-slate-100">
      <header className="flex items-center justify-between bg-white px-6 py-5 shadow-sm">
        <h1 className="text-2xl font-bold text-indigo-700">
          PlacementPilot Admin
        </h1>

        <button
          onClick={handleLogout}
          disabled={isLoggingOut}
          className="rounded-lg bg-red-500 px-5 py-2 font-semibold text-white hover:bg-red-600 disabled:opacity-60"
        >
          {isLoggingOut ? "Logging out..." : "Logout"}
        </button>
      </header>

      <main className="mx-auto max-w-6xl px-6 py-10">
        {/* Administrator information */}
        <section className="rounded-2xl bg-white p-8 shadow-sm">
          <p className="text-sm font-medium text-indigo-600">
            ADMINISTRATOR DASHBOARD
          </p>

          <h2 className="mt-3 text-3xl font-bold text-slate-800">
            Welcome, {currentAdmin?.full_name || "Administrator"}!
          </h2>

          <p className="mt-3 text-slate-500">
            Manage users and oversee the PlacementPilot platform.
          </p>

          <div className="mt-6 border-t border-slate-200 pt-5">
            <p className="text-sm text-slate-600">
              <strong>Email:</strong> {currentAdmin?.email || "Not available"}
            </p>

            <p className="mt-2 text-sm text-slate-600">
              <strong>Role:</strong> Administrator
            </p>
          </div>
        </section>

        {/* Platform statistics */}
        <section className="mt-8 rounded-xl bg-white p-6 shadow-sm">
          <h3 className="font-semibold text-slate-800">Platform Overview</h3>

          <p className="mt-2 text-sm text-slate-500">
            Monitor the platform and its activities.
          </p>

          {isLoadingStatistics && (
            <p className="mt-6 text-sm text-slate-600">
              Loading platform statistics...
            </p>
          )}

          {!isLoadingStatistics && statisticsError && (
            <div className="mt-5 rounded-lg bg-red-50 p-4">
              <p role="alert" className="text-sm text-red-700">
                {statisticsError}
              </p>
              <button
                type="button"
                onClick={() => {
                  setIsLoadingStatistics(true);
                  setStatisticsError("");
                  setStatistics(null);
                  // Re-fetch by reloading the dashboard.
                  window.location.reload();
                }}
                className="mt-3 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
              >
                Try again
              </button>
            </div>
          )}

          {!isLoadingStatistics && statistics && (
            <div className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <div className="rounded-xl border border-indigo-100 bg-indigo-50 p-5">
                <p className="text-sm font-medium text-indigo-700">
                  Total Users
                </p>
                <p className="mt-3 text-3xl font-bold text-indigo-900">
                  {statistics.total_users}
                </p>
              </div>

              <div className="rounded-xl border border-blue-100 bg-blue-50 p-5">
                <p className="text-sm font-medium text-blue-700">
                  Total Students
                </p>
                <p className="mt-3 text-3xl font-bold text-blue-900">
                  {statistics.total_students}
                </p>
              </div>

              <div className="rounded-xl border border-purple-100 bg-purple-50 p-5">
                <p className="text-sm font-medium text-purple-700">
                  Total Admins
                </p>
                <p className="mt-3 text-3xl font-bold text-purple-900">
                  {statistics.total_admins}
                </p>
              </div>

              <div className="rounded-xl border border-green-100 bg-green-50 p-5">
                <p className="text-sm font-medium text-green-700">
                  Active Users
                </p>
                <p className="mt-3 text-3xl font-bold text-green-900">
                  {statistics.active_users}
                </p>
              </div>
            </div>
          )}
        </section>

        {/* User management */}
        <section className="mt-8 rounded-xl bg-white p-6 shadow-sm">
          <div className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <h3 className="font-semibold text-slate-800">User Management</h3>
              <p className="mt-2 text-sm text-slate-500">
                Manage student accounts and account status.
              </p>
            </div>

            {!isLoadingUsers && !loadError && (
              <p className="text-sm text-slate-500">
                {users.length} {users.length === 1 ? "user" : "users"}
              </p>
            )}
          </div>

          {successMessage && (
            <p
              role="status"
              className="mt-5 rounded-lg bg-green-50 p-3 text-sm text-green-700"
            >
              {successMessage}
            </p>
          )}

          {actionError && (
            <p
              role="alert"
              className="mt-5 rounded-lg bg-red-50 p-3 text-sm text-red-700"
            >
              {actionError}
            </p>
          )}

          {isLoadingUsers && (
            <p className="mt-6 text-sm text-slate-600">Loading users...</p>
          )}

          {!isLoadingUsers && loadError && (
            <div className="mt-6 rounded-lg bg-red-50 p-4">
              <p role="alert" className="text-sm text-red-700">
                {loadError}
              </p>

              <button
                type="button"
                onClick={() => {
                  setIsLoadingUsers(true);
                  setLoadError("");
                  setUsersRequestId((currentId) => currentId + 1);
                }}
                className="mt-3 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
              >
                Try again
              </button>
            </div>
          )}

          {!isLoadingUsers && !loadError && users.length === 0 && (
            <p className="mt-6 text-sm text-slate-500">
              No registered users were found.
            </p>
          )}

          {!isLoadingUsers && !loadError && users.length > 0 && (
            <div className="mt-6 overflow-x-auto">
              <table className="min-w-full border-collapse text-left text-sm">
                <thead>
                  <tr className="border-b border-slate-200 text-xs font-semibold uppercase tracking-wide text-slate-500">
                    <th className="px-3 py-3">Name</th>
                    <th className="px-3 py-3">Email</th>
                    <th className="px-3 py-3">Role</th>
                    <th className="px-3 py-3">Verification</th>
                    <th className="px-3 py-3">Account status</th>
                    <th className="px-3 py-3">Registered</th>
                    <th className="px-3 py-3">Action</th>
                  </tr>
                </thead>

                <tbody>
                  {users.map((account) => {
                    const ownAccount = isOwnAccount(account, currentAdmin);

                    const isUpdating = pendingUserId === account.id;

                    return (
                      <tr
                        key={account.id}
                        className="border-b border-slate-100 align-middle"
                      >
                        <td className="px-3 py-4 font-medium text-slate-800">
                          {account.full_name}
                        </td>

                        <td className="px-3 py-4 text-slate-600">
                          {account.email}
                        </td>

                        <td className="px-3 py-4 text-slate-600">
                          {formatRole(account.role)}
                        </td>

                        <td className="px-3 py-4">
                          <span
                            className={`inline-flex rounded-full px-2.5 py-1 text-xs font-semibold ${
                              account.is_verified
                                ? "bg-green-50 text-green-700"
                                : "bg-amber-50 text-amber-700"
                            }`}
                          >
                            {account.is_verified ? "Verified" : "Not verified"}
                          </span>
                        </td>

                        <td className="px-3 py-4">
                          <span
                            className={`inline-flex rounded-full px-2.5 py-1 text-xs font-semibold ${
                              account.is_active
                                ? "bg-indigo-50 text-indigo-700"
                                : "bg-slate-100 text-slate-600"
                            }`}
                          >
                            {account.is_active ? "Active" : "Inactive"}
                          </span>
                        </td>

                        <td className="whitespace-nowrap px-3 py-4 text-slate-600">
                          {formatRegistrationDate(account.created_at)}
                        </td>

                        <td className="px-3 py-4">
                          {ownAccount && account.is_active ? (
                            <span className="text-xs font-medium text-slate-500">
                              Current account
                            </span>
                          ) : account.is_active ? (
                            <button
                              type="button"
                              onClick={() => requestDeactivation(account)}
                              disabled={pendingUserId !== null}
                              className="rounded-lg border border-red-300 px-3 py-1.5 text-xs font-semibold text-red-600 hover:bg-red-50 disabled:cursor-not-allowed disabled:opacity-60"
                            >
                              Deactivate
                            </button>
                          ) : (
                            <button
                              type="button"
                              onClick={() => {
                                void updateAccountStatus(account, true);
                              }}
                              disabled={pendingUserId !== null}
                              className="rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-60"
                            >
                              {isUpdating ? "Activating..." : "Activate"}
                            </button>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </main>

      {/* Deactivation confirmation dialog */}
      {confirmUser && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 px-4">
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby="deactivate-title"
            className="w-full max-w-md rounded-2xl bg-white p-6 shadow-xl"
          >
            <h3
              id="deactivate-title"
              className="text-xl font-bold text-slate-800"
            >
              Deactivate account
            </h3>

            <p className="mt-3 text-sm text-slate-600">
              Deactivate <strong>{confirmUser.full_name}</strong> (
              {confirmUser.email})? This person will no longer be able to sign
              in until the account is activated again.
            </p>

            {actionError && (
              <p
                role="alert"
                className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700"
              >
                {actionError}
              </p>
            )}

            <div className="mt-6 flex justify-end gap-3">
              <button
                type="button"
                onClick={() => setConfirmUser(null)}
                disabled={pendingUserId !== null}
                className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-60"
              >
                Cancel
              </button>

              <button
                type="button"
                onClick={() => {
                  void updateAccountStatus(confirmUser, false);
                }}
                disabled={pendingUserId !== null}
                className="rounded-lg bg-red-500 px-4 py-2 text-sm font-semibold text-white hover:bg-red-600 disabled:opacity-60"
              >
                {pendingUserId === confirmUser.id
                  ? "Deactivating..."
                  : "Deactivate"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default AdminDashboard;
