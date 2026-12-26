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

function ResumeManagement() {
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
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

      // Corrected endpoint: backend expects /resumes (plural).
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

  return (
    <section className="bg-white rounded-2xl shadow-sm border border-slate-200 p-6 mt-6">
      <div className="mb-5">
        <h2 className="text-xl font-semibold text-indigo-700">
          Resume Management
        </h2>

        <p className="text-sm text-slate-500 mt-1">
          Upload and manage your resumes for placement opportunities.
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
    </section>
  );
}

export default ResumeManagement;
