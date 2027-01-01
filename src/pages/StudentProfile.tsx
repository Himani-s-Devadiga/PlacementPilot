import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { apiFetch } from "../services/api";

import AcademicDetails from "../components/AcademicDetails";
import SkillsManagement from "../components/SkillsManagement";
import CareerPreferences from "../components/CareerPreferences";
import ResumeManagement, {
  type ResumeExtractionSuggestions,
} from "../components/ResumeManagement";

interface PersonalInfo {
  phone: string | null;
  date_of_birth: string | null;
  gender: string | null;
  city: string | null;
  state: string | null;
  linkedin_url: string | null;
  github_url: string | null;
  portfolio_url: string | null;
  summary: string | null;
}

interface StudentProfile {
  account: {
    full_name: string;
    email: string;
  };
  personal: PersonalInfo | null;
  completion_percentage: number;
}

const emptyPersonalInfo: PersonalInfo = {
  phone: "",
  date_of_birth: "",
  gender: "",
  city: "",
  state: "",
  linkedin_url: "",
  github_url: "",
  portfolio_url: "",
  summary: "",
};

function StudentProfilePage() {
  const navigate = useNavigate();

  const [profile, setProfile] = useState<StudentProfile | null>(null);
  const [formData, setFormData] = useState<PersonalInfo>(emptyPersonalInfo);

  const [extractedSuggestions, setExtractedSuggestions] =
    useState<ResumeExtractionSuggestions | null>(null);

  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  async function loadProfile() {
    const response = await apiFetch("/api/profile");

    if (response.status === 401 || response.status === 403) {
      navigate("/login", { replace: true });
      return;
    }

    if (!response.ok) {
      throw new Error("Unable to load your profile.");
    }

    const data: StudentProfile = await response.json();

    setProfile(data);
    setFormData({
      ...emptyPersonalInfo,
      ...(data.personal || {}),
    });
  }

  useEffect(() => {
    async function initializeProfile() {
      try {
        await loadProfile();
      } catch (err) {
        setError(err instanceof Error ? err.message : "Something went wrong.");
      } finally {
        setIsLoading(false);
      }
    }

    initializeProfile();
  }, [navigate]);

  function handleApplySuggestions(suggestions: ResumeExtractionSuggestions) {
    setExtractedSuggestions(suggestions);

    // Fill only empty personal fields.
    // Existing student information will not be overwritten.
    setFormData((previous) => {
      const updated = { ...previous };
      const personal = suggestions.personal;

      if (!personal) return updated;

      const fields = [
        "phone",
        "city",
        "state",
        "linkedin_url",
        "github_url",
        "portfolio_url",
        "summary",
      ] as const;

      fields.forEach((field) => {
        const suggestedValue = personal[field];

        if (!updated[field]?.trim() && suggestedValue?.trim()) {
          updated[field] = suggestedValue;
        }
      });

      return updated;
    });

    setSuccess("Resume suggestions added. Review your profile sections.");
    setError("");
  }

  function handleChange(field: keyof PersonalInfo, value: string) {
    setFormData((previous) => ({
      ...previous,
      [field]: value,
    }));

    setSuccess("");
    setError("");
  }

  async function handleSave(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();

    setIsSaving(true);
    setError("");
    setSuccess("");

    const payload = {
      phone: formData.phone?.trim() || null,
      date_of_birth: formData.date_of_birth || null,
      gender: formData.gender || null,
      city: formData.city?.trim() || null,
      state: formData.state?.trim() || null,
      linkedin_url: formData.linkedin_url?.trim() || null,
      github_url: formData.github_url?.trim() || null,
      portfolio_url: formData.portfolio_url?.trim() || null,
      summary: formData.summary?.trim() || null,
    };

    try {
      const response = await apiFetch("/api/profile/personal", {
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
          : result?.detail || "Unable to save personal information.";

        throw new Error(message);
      }

      await loadProfile();
      setSuccess("Personal information saved successfully!");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong.");
    } finally {
      setIsSaving(false);
    }
  }

  function handleCancel() {
    setFormData({
      ...emptyPersonalInfo,
      ...(profile?.personal || {}),
    });

    setError("");
    setSuccess("");
  }

  const inputClass =
    "mt-2 w-full rounded-lg border border-slate-300 bg-white px-4 py-3 text-sm outline-none transition focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100";

  return (
    <div className="min-h-screen bg-slate-100">
      <header className="flex items-center justify-between bg-white px-6 py-5 shadow-sm">
        <h1 className="text-2xl font-bold text-indigo-700">PlacementPilot</h1>

        <button
          onClick={() => navigate("/dashboard")}
          className="rounded-lg border border-slate-300 px-4 py-2 font-medium text-slate-700 hover:bg-slate-100"
        >
          Back to Dashboard
        </button>
      </header>

      <main className="mx-auto max-w-6xl px-6 py-10">
        <section className="rounded-2xl bg-white p-8 shadow-sm">
          <p className="text-sm font-semibold text-indigo-600">
            STUDENT PROFILE
          </p>

          <h2 className="mt-2 text-3xl font-bold text-slate-800">My Profile</h2>

          <p className="mt-2 text-slate-500">
            Upload your resume to prefill available details, then review and
            complete your profile.
          </p>

          {isLoading && (
            <p className="mt-8 text-slate-500">Loading your profile...</p>
          )}

          {error && (
            <div className="mt-6 rounded-lg bg-red-50 p-4 text-sm text-red-700">
              {error}
            </div>
          )}

          {!isLoading && profile && (
            <>
              {/* Profile Completion */}
              <div className="mt-8">
                <div className="flex items-center justify-between">
                  <h3 className="font-semibold text-slate-800">
                    Profile Completion
                  </h3>

                  <span className="font-bold text-indigo-700">
                    {profile.completion_percentage}%
                  </span>
                </div>

                <div className="mt-3 h-3 overflow-hidden rounded-full bg-slate-200">
                  <div
                    className="h-full rounded-full bg-indigo-600 transition-all"
                    style={{
                      width: `${profile.completion_percentage}%`,
                    }}
                  />
                </div>
              </div>

              {/* Resume Management - First */}
              <ResumeManagement onApplySuggestions={handleApplySuggestions} />

              {/* Personal Information */}
              <div className="mt-8 border-t border-slate-200 pt-6">
                <h3 className="text-lg font-bold text-slate-800">
                  Personal Information
                </h3>

                <p className="mt-1 text-sm text-slate-500">
                  Welcome, {profile.account.full_name}. Review the suggested
                  details and fill in any missing information.
                </p>

                <form onSubmit={handleSave} className="mt-6 space-y-6">
                  <div className="grid gap-5 md:grid-cols-2">
                    <div>
                      <label className="text-sm font-medium text-slate-700">
                        Full Name
                      </label>
                      <input
                        value={profile.account.full_name}
                        disabled
                        className={`${inputClass} bg-slate-100`}
                      />
                      <p className="mt-1 text-xs text-slate-400">
                        Managed through your account.
                      </p>
                    </div>

                    <div>
                      <label className="text-sm font-medium text-slate-700">
                        Email Address
                      </label>
                      <input
                        value={profile.account.email}
                        disabled
                        className={`${inputClass} bg-slate-100`}
                      />
                    </div>

                    <div>
                      <label className="text-sm font-medium text-slate-700">
                        Phone Number
                      </label>
                      <input
                        type="tel"
                        minLength={7}
                        maxLength={20}
                        value={formData.phone || ""}
                        onChange={(e) => handleChange("phone", e.target.value)}
                        placeholder="Enter phone number"
                        className={inputClass}
                      />
                    </div>

                    <div>
                      <label className="text-sm font-medium text-slate-700">
                        Date of Birth
                      </label>
                      <input
                        type="date"
                        value={formData.date_of_birth || ""}
                        onChange={(e) =>
                          handleChange("date_of_birth", e.target.value)
                        }
                        className={inputClass}
                      />
                    </div>

                    <div>
                      <label className="text-sm font-medium text-slate-700">
                        Gender
                      </label>
                      <select
                        value={formData.gender || ""}
                        onChange={(e) => handleChange("gender", e.target.value)}
                        className={inputClass}
                      >
                        <option value="">Select gender</option>
                        <option value="female">Female</option>
                        <option value="male">Male</option>
                        <option value="other">Other</option>
                        <option value="prefer_not_to_say">
                          Prefer not to say
                        </option>
                      </select>
                    </div>

                    <div>
                      <label className="text-sm font-medium text-slate-700">
                        City
                      </label>
                      <input
                        value={formData.city || ""}
                        onChange={(e) => handleChange("city", e.target.value)}
                        placeholder="Enter city"
                        className={inputClass}
                      />
                    </div>

                    <div>
                      <label className="text-sm font-medium text-slate-700">
                        State
                      </label>
                      <input
                        value={formData.state || ""}
                        onChange={(e) => handleChange("state", e.target.value)}
                        placeholder="Enter state"
                        className={inputClass}
                      />
                    </div>

                    <div>
                      <label className="text-sm font-medium text-slate-700">
                        LinkedIn Profile
                      </label>
                      <input
                        type="url"
                        value={formData.linkedin_url || ""}
                        onChange={(e) =>
                          handleChange("linkedin_url", e.target.value)
                        }
                        placeholder="https://linkedin.com/in/..."
                        className={inputClass}
                      />
                    </div>

                    <div>
                      <label className="text-sm font-medium text-slate-700">
                        GitHub Profile
                      </label>
                      <input
                        type="url"
                        value={formData.github_url || ""}
                        onChange={(e) =>
                          handleChange("github_url", e.target.value)
                        }
                        placeholder="https://github.com/..."
                        className={inputClass}
                      />
                    </div>

                    <div>
                      <label className="text-sm font-medium text-slate-700">
                        Portfolio Website
                      </label>
                      <input
                        type="url"
                        value={formData.portfolio_url || ""}
                        onChange={(e) =>
                          handleChange("portfolio_url", e.target.value)
                        }
                        placeholder="https://yourportfolio.com"
                        className={inputClass}
                      />
                    </div>
                  </div>

                  <div>
                    <div className="flex items-center justify-between">
                      <label className="text-sm font-medium text-slate-700">
                        Professional Summary
                      </label>

                      <span className="text-xs text-slate-400">
                        {(formData.summary || "").length}/1000
                      </span>
                    </div>

                    <textarea
                      rows={5}
                      maxLength={1000}
                      value={formData.summary || ""}
                      onChange={(e) => handleChange("summary", e.target.value)}
                      placeholder="Write a short introduction about yourself, your interests, strengths and career goals..."
                      className={inputClass}
                    />
                  </div>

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
                      {isSaving ? "Saving..." : "Save Changes"}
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
              </div>

              {/* Academic Details */}
              <AcademicDetails suggestions={extractedSuggestions?.academic} />

              {/* Skills Management */}
              <SkillsManagement suggestions={extractedSuggestions?.skills} />

              {/* Career Preferences */}
              <CareerPreferences />
            </>
          )}
        </section>
      </main>
    </div>
  );
}

export default StudentProfilePage;
