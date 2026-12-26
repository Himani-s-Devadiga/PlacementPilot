import { useEffect, useState } from "react";
import { apiFetch } from "../services/api";

type WorkMode = "onsite" | "remote" | "hybrid";

interface CareerData {
  career_objective: string | null;
  preferred_work_mode: WorkMode | null;
  willing_to_relocate: boolean | null;
  preferred_roles: string[];
}

const emptyCareerData: CareerData = {
  career_objective: "",
  preferred_work_mode: null,
  willing_to_relocate: null,
  preferred_roles: [],
};

function CareerPreferences() {
  const [career, setCareer] = useState<CareerData>(emptyCareerData);
  const [newRole, setNewRole] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  async function loadCareer() {
    try {
      setLoading(true);
      setError("");

      const response = await apiFetch("/api/profile");

      if (!response.ok) {
        throw new Error("Unable to load career preferences.");
      }

      const data = await response.json();

      setCareer({
        career_objective: data.career?.career_objective ?? "",
        preferred_work_mode: data.career?.preferred_work_mode ?? null,
        willing_to_relocate: data.career?.willing_to_relocate ?? null,
        preferred_roles: data.career?.preferred_roles ?? [],
      });
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Something went wrong while loading your preferences.",
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadCareer();
  }, []);

  function handleAddRole() {
    const role = newRole.trim();

    if (!role) {
      setError("Please enter a role.");
      return;
    }

    if (role.length < 2 || role.length > 80) {
      setError("Role must contain between 2 and 80 characters.");
      return;
    }

    const alreadyExists = career.preferred_roles.some(
      (existingRole) => existingRole.toLowerCase() === role.toLowerCase(),
    );

    if (alreadyExists) {
      setError("This role has already been added.");
      return;
    }

    if (career.preferred_roles.length >= 10) {
      setError("You can add a maximum of 10 preferred roles.");
      return;
    }

    setCareer((previous) => ({
      ...previous,
      preferred_roles: [...previous.preferred_roles, role],
    }));

    setNewRole("");
    setError("");
    setSuccess("");
  }

  function handleRemoveRole(roleToRemove: string) {
    setCareer((previous) => ({
      ...previous,
      preferred_roles: previous.preferred_roles.filter(
        (role) => role !== roleToRemove,
      ),
    }));

    setSuccess("");
    setError("");
  }

  async function handleSave() {
    try {
      setSaving(true);
      setError("");
      setSuccess("");

      const response = await apiFetch("/api/profile/career", {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          career_objective: career.career_objective?.trim() || null,
          preferred_work_mode: career.preferred_work_mode,
          willing_to_relocate: career.willing_to_relocate,
          preferred_roles: career.preferred_roles,
        }),
      });

      if (!response.ok) {
        const data = await response.json().catch(() => null);
        throw new Error(data?.detail || "Unable to save career preferences.");
      }

      await loadCareer();
      setSuccess("Career preferences saved successfully!");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Something went wrong while saving.",
      );
    } finally {
      setSaving(false);
    }
  }

  function handleCancel() {
    setNewRole("");
    setError("");
    setSuccess("");
    loadCareer();
  }

  if (loading) {
    return (
      <section className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
        <p className="text-gray-600">Loading career preferences...</p>
      </section>
    );
  }

  return (
    <section className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
      <div className="mb-6">
        <h2 className="text-xl font-semibold text-gray-800">
          Career Preferences
        </h2>
        <p className="mt-1 text-sm text-gray-500">
          Tell us about your career goals and preferred opportunities.
        </p>
      </div>

      <div className="space-y-5">
        <div>
          <label
            htmlFor="career_objective"
            className="mb-2 block text-sm font-medium text-gray-700"
          >
            Career Objective
          </label>

          <textarea
            id="career_objective"
            value={career.career_objective ?? ""}
            onChange={(event) => {
              setCareer({
                ...career,
                career_objective: event.target.value,
              });
              setSuccess("");
            }}
            maxLength={1000}
            rows={4}
            placeholder="Describe your career goals and the opportunities you are looking for..."
            className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
          />

          <p className="mt-1 text-right text-xs text-gray-400">
            {(career.career_objective ?? "").length}/1000 characters
          </p>
        </div>

        <div>
          <label
            htmlFor="preferred_work_mode"
            className="mb-2 block text-sm font-medium text-gray-700"
          >
            Preferred Work Mode
          </label>

          <select
            id="preferred_work_mode"
            value={career.preferred_work_mode ?? ""}
            onChange={(event) =>
              setCareer({
                ...career,
                preferred_work_mode: event.target.value
                  ? (event.target.value as WorkMode)
                  : null,
              })
            }
            className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:border-blue-500"
          >
            <option value="">Select work mode</option>
            <option value="onsite">Onsite</option>
            <option value="remote">Remote</option>
            <option value="hybrid">Hybrid</option>
          </select>
        </div>

        <div>
          <label
            htmlFor="relocation"
            className="mb-2 block text-sm font-medium text-gray-700"
          >
            Willing to Relocate?
          </label>

          <select
            id="relocation"
            value={
              career.willing_to_relocate === null
                ? ""
                : String(career.willing_to_relocate)
            }
            onChange={(event) =>
              setCareer({
                ...career,
                willing_to_relocate:
                  event.target.value === ""
                    ? null
                    : event.target.value === "true",
              })
            }
            className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:border-blue-500"
          >
            <option value="">Select an option</option>
            <option value="true">Yes</option>
            <option value="false">No</option>
          </select>
        </div>

        <div>
          <label
            htmlFor="preferred_role"
            className="mb-2 block text-sm font-medium text-gray-700"
          >
            Preferred Job Roles
          </label>

          <div className="flex gap-2">
            <input
              id="preferred_role"
              type="text"
              value={newRole}
              onChange={(event) => setNewRole(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter") {
                  event.preventDefault();
                  handleAddRole();
                }
              }}
              maxLength={80}
              placeholder="e.g. Product Analyst"
              className="min-w-0 flex-1 rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:border-blue-500"
            />

            <button
              type="button"
              onClick={handleAddRole}
              className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700"
            >
              Add Role
            </button>
          </div>

          <p className="mt-2 text-xs text-gray-500">
            Add up to 10 roles. You can remove a role before saving.
          </p>

          <div className="mt-3 flex flex-wrap gap-2">
            {career.preferred_roles.map((role) => (
              <span
                key={role}
                className="inline-flex items-center gap-2 rounded-full bg-blue-50 px-3 py-1.5 text-sm text-blue-700"
              >
                {role}
                <button
                  type="button"
                  onClick={() => handleRemoveRole(role)}
                  aria-label={`Remove ${role}`}
                  className="font-bold text-blue-700 hover:text-red-600"
                >
                  ×
                </button>
              </span>
            ))}

            {career.preferred_roles.length === 0 && (
              <p className="text-sm text-gray-400">
                No preferred roles added yet.
              </p>
            )}
          </div>
        </div>
      </div>

      {error && (
        <p className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">
          {error}
        </p>
      )}

      {success && (
        <p className="mt-4 rounded-lg bg-green-50 p-3 text-sm text-green-700">
          {success}
        </p>
      )}

      <div className="mt-6 flex gap-3">
        <button
          type="button"
          onClick={handleSave}
          disabled={saving}
          className="rounded-lg bg-blue-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {saving ? "Saving..." : "Save Career Preferences"}
        </button>

        <button
          type="button"
          onClick={handleCancel}
          disabled={saving}
          className="rounded-lg border border-gray-300 px-5 py-2.5 text-sm font-medium text-gray-700 hover:bg-gray-50 disabled:opacity-50"
        >
          Cancel
        </button>
      </div>
    </section>
  );
}

export default CareerPreferences;
