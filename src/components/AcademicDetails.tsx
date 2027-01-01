import { useEffect, useState } from "react";
import { apiFetch } from "../services/api";

interface AcademicInfo {
  college_name: string | null;
  degree: string | null;
  branch: string | null;
  current_semester: number | null;
  cgpa: number | null;
  graduation_year: number | null;
  tenth_percentage: number | null;
  twelfth_percentage: number | null;
  active_backlogs: number | null;
}

interface AcademicSuggestions {
  college_name?: string | null;
  degree?: string | null;
  branch?: string | null;
  cgpa?: string | number | null;
  graduation_year?: number | null;
  tenth_percentage?: string | number | null;
  twelfth_percentage?: string | number | null;
}

interface AcademicDetailsProps {
  suggestions?: AcademicSuggestions | null;
}

const emptyAcademic: AcademicInfo = {
  college_name: "",
  degree: "",
  branch: "",
  current_semester: null,
  cgpa: null,
  graduation_year: null,
  tenth_percentage: null,
  twelfth_percentage: null,
  active_backlogs: null,
};

function toNumberOrNull(value: unknown): number | null {
  if (value === null || value === undefined || value === "") {
    return null;
  }

  const converted = Number(value);
  return Number.isFinite(converted) ? converted : null;
}

function applyAcademicSuggestions(
  base: AcademicInfo,
  suggestions?: AcademicSuggestions | null,
): AcademicInfo {
  if (!suggestions) {
    return base;
  }

  const updated = { ...base };

  if (!updated.college_name?.trim() && suggestions.college_name?.trim()) {
    updated.college_name = suggestions.college_name;
  }

  if (!updated.degree?.trim() && suggestions.degree?.trim()) {
    updated.degree = suggestions.degree;
  }

  if (!updated.branch?.trim() && suggestions.branch?.trim()) {
    updated.branch = suggestions.branch;
  }

  if (updated.cgpa === null && suggestions.cgpa != null) {
    updated.cgpa = toNumberOrNull(suggestions.cgpa);
  }

  if (
    updated.graduation_year === null &&
    suggestions.graduation_year != null
  ) {
    updated.graduation_year = toNumberOrNull(suggestions.graduation_year);
  }

  if (
    updated.tenth_percentage === null &&
    suggestions.tenth_percentage != null
  ) {
    updated.tenth_percentage = toNumberOrNull(suggestions.tenth_percentage);
  }

  if (
    updated.twelfth_percentage === null &&
    suggestions.twelfth_percentage != null
  ) {
    updated.twelfth_percentage = toNumberOrNull(suggestions.twelfth_percentage);
  }

  return updated;
}

function AcademicDetails({ suggestions }: AcademicDetailsProps) {
  const [formData, setFormData] = useState<AcademicInfo>(emptyAcademic);
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  async function loadAcademicDetails() {
    const response = await apiFetch("/api/profile");

    if (!response.ok) {
      throw new Error("Unable to load academic details.");
    }

    const data = await response.json();
    const academic = data.academic || {};
    const loaded: AcademicInfo = {
      college_name: academic.college_name ?? "",
      degree: academic.degree ?? "",
      branch: academic.branch ?? "",
      current_semester: toNumberOrNull(academic.current_semester),
      cgpa: toNumberOrNull(academic.cgpa),
      graduation_year: toNumberOrNull(academic.graduation_year),
      tenth_percentage: toNumberOrNull(academic.tenth_percentage),
      twelfth_percentage: toNumberOrNull(academic.twelfth_percentage),
      active_backlogs: toNumberOrNull(academic.active_backlogs),
    };

    // Keep anything the student already typed before this response returned.
    // Saved values still fill fields the student has not touched.
    setFormData((previous) => ({
      college_name: previous.college_name?.trim()
        ? previous.college_name
        : loaded.college_name,
      degree: previous.degree?.trim() ? previous.degree : loaded.degree,
      branch: previous.branch?.trim() ? previous.branch : loaded.branch,
      current_semester:
        previous.current_semester !== null
          ? previous.current_semester
          : loaded.current_semester,
      cgpa: previous.cgpa !== null ? previous.cgpa : loaded.cgpa,
      graduation_year:
        previous.graduation_year !== null
          ? previous.graduation_year
          : loaded.graduation_year,
      tenth_percentage:
        previous.tenth_percentage !== null
          ? previous.tenth_percentage
          : loaded.tenth_percentage,
      twelfth_percentage:
        previous.twelfth_percentage !== null
          ? previous.twelfth_percentage
          : loaded.twelfth_percentage,
      active_backlogs:
        previous.active_backlogs !== null
          ? previous.active_backlogs
          : loaded.active_backlogs,
    }));
  }

  useEffect(() => {
    async function initialize() {
      try {
        await loadAcademicDetails();
      } catch (err) {
        setError(err instanceof Error ? err.message : "Something went wrong.");
      } finally {
        setIsLoading(false);
      }
    }

    initialize();
  }, []);

  // Apply suggestions only after the saved profile is loaded, and only
  // into fields that are still empty.
  useEffect(() => {
    if (isLoading || !suggestions) return;

    setFormData((previous) => applyAcademicSuggestions(previous, suggestions));
    setError("");
    setSuccess(
      "Resume suggestions added. Please review your academic details.",
    );
  }, [suggestions, isLoading]);

  function handleChange(field: keyof AcademicInfo, value: string) {
    setFormData((previous) => ({
      ...previous,
      [field]:
        field === "college_name" || field === "degree" || field === "branch"
          ? value
          : value === ""
            ? null
            : Number(value),
    }));

    setError("");
    setSuccess("");
  }

  async function handleSave(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();

    setIsSaving(true);
    setError("");
    setSuccess("");

    const payload = {
      ...formData,
      college_name: formData.college_name?.trim() || null,
      degree: formData.degree?.trim() || null,
      branch: formData.branch?.trim() || null,
    };

    try {
      const response = await apiFetch("/api/profile/academic", {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(payload),
      });

      const result = await response.json().catch(() => null);

      if (!response.ok) {
        const message = Array.isArray(result?.detail)
          ? result.detail.map((item: { msg: string }) => item.msg).join(", ")
          : result?.detail || "Unable to save academic details.";

        throw new Error(message);
      }

      await loadAcademicDetails();
      setSuccess("Academic details saved successfully!");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong.");
    } finally {
      setIsSaving(false);
    }
  }

  async function handleCancel() {
    setError("");
    setSuccess("");

    try {
      await loadAcademicDetails();
    } catch {
      setError("Unable to restore saved academic details.");
    }
  }

  const inputClass =
    "mt-2 w-full rounded-lg border border-slate-300 bg-white px-4 py-3 text-sm outline-none transition focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100";

  return (
    <section className="mt-8 border-t border-slate-200 pt-8">
      <h3 className="text-lg font-bold text-slate-800">Academic Details</h3>

      <p className="mt-1 text-sm text-slate-500">
        Review the details extracted from your resume and complete any missing
        information.
      </p>

      {isLoading && (
        <p className="mt-6 text-slate-500">Loading academic details...</p>
      )}

      {!isLoading && (
        <form onSubmit={handleSave} className="mt-6 space-y-6">
          <div className="grid gap-5 md:grid-cols-2">
            <div>
              <label className="text-sm font-medium text-slate-700">
                College Name
              </label>
              <input
                value={formData.college_name || ""}
                onChange={(e) => handleChange("college_name", e.target.value)}
                maxLength={150}
                placeholder="Enter college name"
                className={inputClass}
              />
            </div>

            <div>
              <label className="text-sm font-medium text-slate-700">
                Degree
              </label>
              <input
                value={formData.degree || ""}
                onChange={(e) => handleChange("degree", e.target.value)}
                maxLength={150}
                placeholder="e.g. B.E., B.Tech"
                className={inputClass}
              />
            </div>

            <div>
              <label className="text-sm font-medium text-slate-700">
                Branch / Specialization
              </label>
              <input
                value={formData.branch || ""}
                onChange={(e) => handleChange("branch", e.target.value)}
                maxLength={150}
                placeholder="e.g. Computer Science and Data Science"
                className={inputClass}
              />
            </div>

            <div>
              <label className="text-sm font-medium text-slate-700">
                Current Semester
              </label>
              <select
                value={formData.current_semester ?? ""}
                onChange={(e) =>
                  handleChange("current_semester", e.target.value)
                }
                className={inputClass}
              >
                <option value="">Select semester</option>
                {Array.from({ length: 8 }, (_, i) => (
                  <option key={i + 1} value={i + 1}>
                    Semester {i + 1}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="text-sm font-medium text-slate-700">
                Current CGPA
              </label>
              <input
                type="number"
                min="0"
                max="10"
                step="0.01"
                value={formData.cgpa ?? ""}
                onChange={(e) => handleChange("cgpa", e.target.value)}
                placeholder="e.g. 8.24"
                className={inputClass}
              />
            </div>

            <div>
              <label className="text-sm font-medium text-slate-700">
                Graduation Year
              </label>
              <input
                type="number"
                min="1990"
                max="2100"
                value={formData.graduation_year ?? ""}
                onChange={(e) =>
                  handleChange("graduation_year", e.target.value)
                }
                placeholder="e.g. 2027"
                className={inputClass}
              />
            </div>

            <div>
              <label className="text-sm font-medium text-slate-700">
                10th Percentage
              </label>
              <input
                type="number"
                min="0"
                max="100"
                step="0.01"
                value={formData.tenth_percentage ?? ""}
                onChange={(e) =>
                  handleChange("tenth_percentage", e.target.value)
                }
                placeholder="e.g. 96.32"
                className={inputClass}
              />
            </div>

            <div>
              <label className="text-sm font-medium text-slate-700">
                12th / PUC Percentage
              </label>
              <input
                type="number"
                min="0"
                max="100"
                step="0.01"
                value={formData.twelfth_percentage ?? ""}
                onChange={(e) =>
                  handleChange("twelfth_percentage", e.target.value)
                }
                placeholder="e.g. 92.83"
                className={inputClass}
              />
            </div>

            <div>
              <label className="text-sm font-medium text-slate-700">
                Active Backlogs
              </label>
              <input
                type="number"
                min="0"
                max="20"
                step="1"
                value={formData.active_backlogs ?? ""}
                onChange={(e) =>
                  handleChange("active_backlogs", e.target.value)
                }
                placeholder="Enter number of active backlogs"
                className={inputClass}
              />
            </div>
          </div>

          {error && (
            <div className="rounded-lg bg-red-50 p-4 text-sm text-red-700">
              {error}
            </div>
          )}

          {success && (
            <div className="rounded-lg bg-green-50 p-4 text-sm text-green-700">
              {success}
            </div>
          )}

          <div className="flex flex-wrap gap-3">
            <button
              type="submit"
              disabled={isSaving}
              className="rounded-lg bg-indigo-600 px-6 py-3 font-semibold text-white transition hover:bg-indigo-700 disabled:opacity-60"
            >
              {isSaving ? "Saving..." : "Save Academic Details"}
            </button>

            <button
              type="button"
              onClick={handleCancel}
              disabled={isSaving}
              className="rounded-lg border border-slate-300 px-6 py-3 font-semibold text-slate-700 hover:bg-slate-100"
            >
              Cancel
            </button>
          </div>
        </form>
      )}
    </section>
  );
}

export default AcademicDetails;
