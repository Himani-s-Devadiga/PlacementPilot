import { useEffect, useState, type ChangeEvent } from "react";
import { apiFetch } from "../services/api";

interface Resume {
  id: string;
  original_filename: string;
  mime_type: string;
  size_bytes: number;
  is_primary: boolean;
  uploaded_at: string;
}

export interface ResumeExtractionSuggestions {
  personal: {
    phone?: string | null;
    city?: string | null;
    state?: string | null;
    linkedin_url?: string | null;
    github_url?: string | null;
    portfolio_url?: string | null;
    summary?: string | null;
  } | null;
  academic: {
    college_name?: string | null;
    degree?: string | null;
    branch?: string | null;
    cgpa?: string | number | null;
    graduation_year?: number | null;
    tenth_percentage?: string | number | null;
    twelfth_percentage?: string | number | null;
  } | null;
  skills: string[];
}

interface ResumeExtractionResponse {
  suggestions: ResumeExtractionSuggestions;
  warnings: string[];
}

interface ResumeManagementProps {
  onApplySuggestions?: (suggestions: ResumeExtractionSuggestions) => void;
}

function ResumeManagement({ onApplySuggestions }: ResumeManagementProps) {
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [extractingId, setExtractingId] = useState<string | null>(null);
  const [pendingSuggestions, setPendingSuggestions] =
    useState<ResumeExtractionSuggestions | null>(null);
  const [warnings, setWarnings] = useState<string[]>([]);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const MAX_SIZE = 5 * 1024 * 1024;
  const MAX_RESUMES = 3;

  async function loadResumes() {
    try {
      setError("");
      const response = await apiFetch("/api/profile");

      if (!response.ok) {
        throw new Error("Unable to load your resumes.");
      }

      const data = await response.json();
      setResumes(data.resumes || []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadResumes();
  }, []);

  function formatSize(bytes: number) {
    return `${(bytes / 1024 / 1024).toFixed(2)} MB`;
  }

  function formatDate(date: string) {
    return new Date(date).toLocaleDateString("en-IN", {
      day: "numeric",
      month: "short",
      year: "numeric",
    });
  }

  async function handleUpload(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) return;

    setError("");
    setSuccess("");

    const allowedExtensions = [".pdf", ".doc", ".docx"];
    const extension = file.name
      .substring(file.name.lastIndexOf("."))
      .toLowerCase();

    if (!allowedExtensions.includes(extension)) {
      setError("Only PDF, DOC and DOCX files are allowed.");
      event.target.value = "";
      return;
    }

    if (file.size > MAX_SIZE) {
      setError("File size must not exceed 5 MB.");
      event.target.value = "";
      return;
    }

    if (resumes.length >= MAX_RESUMES) {
      setError("You can upload a maximum of 3 resumes.");
      event.target.value = "";
      return;
    }

    try {
      setUploading(true);

      const formData = new FormData();
      formData.append("file", file);

      const response = await apiFetch("/api/profile/resumes", {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.detail || "Resume upload failed.");
      }

      setSuccess("Resume uploaded successfully!");
      await loadResumes();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Resume upload failed.");
    } finally {
      setUploading(false);
      event.target.value = "";
    }
  }

  async function handleExtract(resume: Resume) {
    try {
      setError("");
      setSuccess("");
      setPendingSuggestions(null);
      setWarnings([]);
      setExtractingId(resume.id);

      const response = await apiFetch(
        `/api/profile/resumes/${resume.id}/extract`,
        { method: "POST" },
      );

      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.detail || "Unable to extract resume details.");
      }

      const data: ResumeExtractionResponse = await response.json();

      setPendingSuggestions(data.suggestions);
      setWarnings(data.warnings || []);
      setSuccess("Resume analysed. Review the detected details below.");
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Resume extraction failed.",
      );
    } finally {
      setExtractingId(null);
    }
  }

  function handleApplySuggestions() {
    if (!pendingSuggestions || !onApplySuggestions) return;

    onApplySuggestions(pendingSuggestions);
    setPendingSuggestions(null);
    setWarnings([]);
    setSuccess(
      "Suggestions added to your profile fields. Review and save each section.",
    );
  }

  async function handleSetPrimary(resumeId: string) {
    try {
      setError("");
      setSuccess("");

      const response = await apiFetch(
        `/api/profile/resumes/${resumeId}/primary`,
        { method: "PATCH" },
      );

      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.detail || "Unable to set primary resume.");
      }

      setSuccess("Primary resume updated successfully!");
      await loadResumes();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong.");
    }
  }

  async function handleDownload(resume: Resume) {
    try {
      setError("");

      const response = await apiFetch(
        `/api/profile/resumes/${resume.id}/download`,
      );

      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.detail || "Unable to download resume.");
      }

      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");

      link.href = url;
      link.download = resume.original_filename;

      document.body.appendChild(link);
      link.click();
      link.remove();

      window.URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Download failed.");
    }
  }

  async function handleDelete(resumeId: string) {
    const confirmed = window.confirm(
      "Are you sure you want to delete this resume?",
    );

    if (!confirmed) return;

    try {
      setError("");
      setSuccess("");

      const response = await apiFetch(`/api/profile/resumes/${resumeId}`, {
        method: "DELETE",
      });

      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.detail || "Unable to delete resume.");
      }

      setSuccess("Resume deleted successfully!");
      await loadResumes();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Delete failed.");
    }
  }

  const detectedPersonalCount = pendingSuggestions?.personal
    ? Object.values(pendingSuggestions.personal).filter(Boolean).length
    : 0;

  const detectedAcademicCount = pendingSuggestions?.academic
    ? Object.values(pendingSuggestions.academic).filter(
        (value) => value !== null && value !== undefined && value !== "",
      ).length
    : 0;

  return (
    <section className="bg-white rounded-2xl shadow-sm border border-slate-200 p-6 mt-6">
      <div className="mb-5">
        <h2 className="text-xl font-semibold text-indigo-700">
          Resume Management
        </h2>
        <p className="text-sm text-slate-500 mt-1">
          Upload your resume and use it to prefill your profile details.
        </p>
      </div>

      {error && (
        <div className="mb-4 rounded-lg bg-red-50 border border-red-200 p-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {success && (
        <div className="mb-4 rounded-lg bg-green-50 border border-green-200 p-3 text-sm text-green-700">
          {success}
        </div>
      )}

      <div className="border-2 border-dashed border-slate-300 rounded-xl p-6 text-center">
        <div className="text-3xl mb-2">📄</div>
        <h3 className="font-medium text-slate-800">Upload your resume</h3>

        <p className="text-sm text-slate-500 mt-1 mb-4">
          PDF, DOC or DOCX · Maximum 5 MB · Up to 3 resumes
        </p>

        <label className="inline-block cursor-pointer bg-indigo-600 hover:bg-indigo-700 text-white px-5 py-2 rounded-lg text-sm font-medium">
          {uploading ? "Uploading..." : "Choose File"}
          <input
            type="file"
            accept=".pdf,.doc,.docx"
            onChange={handleUpload}
            disabled={uploading || resumes.length >= MAX_RESUMES}
            className="hidden"
          />
        </label>

        <p className="text-xs text-slate-400 mt-3">
          {resumes.length} of {MAX_RESUMES} resumes uploaded
        </p>
      </div>

      <div className="mt-6">
        <h3 className="font-semibold text-slate-800 mb-3">
          Your Uploaded Resumes
        </h3>

        {loading ? (
          <p className="text-sm text-slate-500">Loading resumes...</p>
        ) : resumes.length === 0 ? (
          <p className="text-sm text-slate-500 bg-slate-50 rounded-lg p-4">
            You haven't uploaded any resumes yet.
          </p>
        ) : (
          <div className="space-y-3">
            {resumes.map((resume) => (
              <div
                key={resume.id}
                className="border border-slate-200 rounded-xl p-4"
              >
                <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <p className="font-medium text-slate-800 break-all">
                        {resume.original_filename}
                      </p>

                      {resume.is_primary && (
                        <span className="text-xs bg-green-100 text-green-700 px-2 py-1 rounded-full">
                          Primary
                        </span>
                      )}
                    </div>

                    <p className="text-xs text-slate-500 mt-1">
                      {formatSize(resume.size_bytes)} · Uploaded{" "}
                      {formatDate(resume.uploaded_at)}
                    </p>
                  </div>

                  <div className="flex flex-wrap gap-2">
                    <button
                      type="button"
                      onClick={() => handleExtract(resume)}
                      disabled={extractingId !== null}
                      className="px-3 py-2 text-sm rounded-lg bg-indigo-600 text-white hover:bg-indigo-700 disabled:opacity-50"
                    >
                      {extractingId === resume.id
                        ? "Analysing..."
                        : "Extract Details"}
                    </button>

                    <button
                      type="button"
                      onClick={() => handleDownload(resume)}
                      className="px-3 py-2 text-sm rounded-lg border border-indigo-200 text-indigo-700 hover:bg-indigo-50"
                    >
                      Download
                    </button>

                    {!resume.is_primary && (
                      <button
                        type="button"
                        onClick={() => handleSetPrimary(resume.id)}
                        className="px-3 py-2 text-sm rounded-lg border border-green-200 text-green-700 hover:bg-green-50"
                      >
                        Set Primary
                      </button>
                    )}

                    <button
                      type="button"
                      onClick={() => handleDelete(resume.id)}
                      className="px-3 py-2 text-sm rounded-lg border border-red-200 text-red-700 hover:bg-red-50"
                    >
                      Delete
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {pendingSuggestions && (
        <div className="mt-6 border border-indigo-200 bg-indigo-50/50 rounded-xl p-5">
          <h3 className="font-semibold text-slate-800">
            Detected Resume Details
          </h3>

          <p className="text-sm text-slate-600 mt-1">
            We found some information in your resume. Review it before applying.
          </p>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 mt-4">
            <div className="bg-white rounded-lg p-3 border border-slate-200">
              <p className="text-xl font-semibold text-indigo-700">
                {detectedPersonalCount}
              </p>
              <p className="text-xs text-slate-500">Personal details</p>
            </div>

            <div className="bg-white rounded-lg p-3 border border-slate-200">
              <p className="text-xl font-semibold text-indigo-700">
                {detectedAcademicCount}
              </p>
              <p className="text-xs text-slate-500">Academic details</p>
            </div>

            <div className="bg-white rounded-lg p-3 border border-slate-200">
              <p className="text-xl font-semibold text-indigo-700">
                {pendingSuggestions.skills.length}
              </p>
              <p className="text-xs text-slate-500">Skills detected</p>
            </div>
          </div>

          {pendingSuggestions.academic && (
            <div className="mt-4 grid grid-cols-1 sm:grid-cols-2 gap-3">
              {[
                ["College", pendingSuggestions.academic.college_name],
                ["Degree", pendingSuggestions.academic.degree],
                ["Branch", pendingSuggestions.academic.branch],
                ["CGPA", pendingSuggestions.academic.cgpa],
                [
                  "Graduation year",
                  pendingSuggestions.academic.graduation_year,
                ],
              ]
                .filter(
                  ([, value]) =>
                    value !== null && value !== undefined && value !== "",
                )
                .map(([label, value]) => (
                  <div
                    key={label}
                    className="bg-white rounded-lg p-3 border border-slate-200"
                  >
                    <p className="text-xs text-slate-500">{label}</p>
                    <p className="text-sm font-medium text-slate-800 mt-1 break-words">
                      {value}
                    </p>
                  </div>
                ))}
            </div>
          )}

          {pendingSuggestions.skills.length > 0 && (
            <div className="mt-4">
              <p className="text-sm font-medium text-slate-700 mb-2">
                Detected skills
              </p>
              <div className="flex flex-wrap gap-2">
                {pendingSuggestions.skills.map((skill) => (
                  <span
                    key={skill}
                    className="text-xs bg-white border border-indigo-200 text-indigo-700 rounded-full px-3 py-1"
                  >
                    {skill}
                  </span>
                ))}
              </div>
            </div>
          )}

          {warnings.length > 0 && (
            <div className="mt-4 text-sm text-amber-700">
              <p className="font-medium">Please note:</p>
              <ul className="list-disc pl-5 mt-1">
                {warnings.map((warning, index) => (
                  <li key={index}>{warning}</li>
                ))}
              </ul>
            </div>
          )}

          {onApplySuggestions && (
            <button
              type="button"
              onClick={handleApplySuggestions}
              className="mt-5 bg-indigo-600 hover:bg-indigo-700 text-white px-5 py-2 rounded-lg text-sm font-medium"
            >
              Apply Suggestions to Profile
            </button>
          )}

          <p className="text-xs text-slate-500 mt-3">
            Your existing profile information will be preserved. You can review
            and save the suggested details in their respective sections.
          </p>
        </div>
      )}
    </section>
  );
}

export default ResumeManagement;
