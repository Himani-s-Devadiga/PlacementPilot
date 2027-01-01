import { useEffect, useState } from "react";
import { apiFetch } from "../services/api";

interface Skill {
  id?: string;
  name: string;
  category: "technical" | "soft";
  proficiency: "beginner" | "intermediate" | "advanced" | "expert" | null;
}

interface SkillsManagementProps {
  suggestions?: string[];
}

const emptySkill: Skill = {
  name: "",
  category: "technical",
  proficiency: "beginner",
};

function SkillsManagement({ suggestions = [] }: SkillsManagementProps) {
  const [skills, setSkills] = useState<Skill[]>([]);
  const [newSkill, setNewSkill] = useState<Skill>({ ...emptySkill });
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  async function loadSkills() {
    const response = await apiFetch("/api/profile");

    if (!response.ok) {
      throw new Error("Unable to load skills.");
    }

    const data = await response.json();
    setSkills(Array.isArray(data.skills) ? data.skills : []);
  }

  useEffect(() => {
    let active = true;

    async function initialize() {
      try {
        const response = await apiFetch("/api/profile");

        if (!response.ok) {
          throw new Error("Unable to load skills.");
        }

        const data = await response.json();

        if (active) {
          setSkills(Array.isArray(data.skills) ? data.skills : []);
        }
      } catch (err) {
        if (active) {
          setError(
            err instanceof Error ? err.message : "Unable to load skills.",
          );
        }
      } finally {
        if (active) {
          setIsLoading(false);
        }
      }
    }

    initialize();

    return () => {
      active = false;
    };
  }, []);

  // Add resume-extracted skills without replacing existing skills.
  useEffect(() => {
    if (isLoading || suggestions.length === 0) {
      return;
    }

    let addedCount = 0;

    setSkills((previous) => {
      const existingNames = new Set(
        previous.map((skill) => skill.name.trim().toLowerCase()),
      );

      const newSuggestions: Skill[] = [];

      for (const suggestion of suggestions) {
        const name = suggestion.trim();
        const normalizedName = name.toLowerCase();

        if (!name || existingNames.has(normalizedName)) {
          continue;
        }

        existingNames.add(normalizedName);

        newSuggestions.push({
          name,
          category: "technical",
          proficiency: "beginner",
        });
      }

      addedCount = newSuggestions.length;

      return [...previous, ...newSuggestions];
    });

    setError("");
    setSuccess(
      addedCount > 0
        ? `${addedCount} new skill(s) added from your resume. Review and click Save Skills to save them.`
        : "No new skills found. Your existing skills are unchanged.",
    );
  }, [suggestions, isLoading]);

  function addSkill() {
    setError("");
    setSuccess("");

    const name = newSkill.name.trim();

    if (!name) {
      setError("Please enter a skill name first.");
      return;
    }

    const alreadyExists = skills.some(
      (skill) => skill.name.trim().toLowerCase() === name.toLowerCase(),
    );

    if (alreadyExists) {
      setError("This skill has already been added.");
      return;
    }

    if (newSkill.category === "technical" && !newSkill.proficiency) {
      setError("Please select a proficiency level.");
      return;
    }

    const skillToAdd: Skill = {
      name,
      category: newSkill.category,
      proficiency:
        newSkill.category === "technical" ? newSkill.proficiency : null,
    };

    setSkills((previous) => [...previous, skillToAdd]);
    setNewSkill({ ...emptySkill });
    setSuccess(`${name} added. Click Save Skills to save your changes.`);
  }

  function removeSkill(index: number) {
    setSkills((previous) => previous.filter((_, i) => i !== index));
    setError("");
    setSuccess("Skill removed from the list. Click Save Skills to confirm.");
  }

  function updateProficiency(index: number, proficiency: Skill["proficiency"]) {
    setSkills((previous) =>
      previous.map((skill, i) =>
        i === index ? { ...skill, proficiency } : skill,
      ),
    );

    setSuccess("");
    setError("");
  }

  async function handleSave() {
    setIsSaving(true);
    setError("");
    setSuccess("");

    try {
      const response = await apiFetch("/api/profile/skills", {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          skills: skills.map((skill) => ({
            name: skill.name.trim(),
            category: skill.category,
            proficiency:
              skill.category === "technical" ? skill.proficiency : null,
          })),
        }),
      });

      const result = await response.json().catch(() => null);

      if (!response.ok) {
        throw new Error(
          typeof result?.detail === "string"
            ? result.detail
            : "Unable to save skills.",
        );
      }

      await loadSkills();
      setSuccess("Skills saved successfully!");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong.");
    } finally {
      setIsSaving(false);
    }
  }

  const inputClass =
    "mt-2 w-full rounded-lg border border-slate-300 bg-white px-4 py-3 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100";

  return (
    <section className="mt-8 border-t border-slate-200 pt-8">
      <h3 className="text-lg font-bold text-slate-800">Skills</h3>

      <p className="mt-1 text-sm text-slate-500">
        Add your technical and soft skills. Skills detected from your resume
        will appear here for review.
      </p>

      {isLoading ? (
        <p className="mt-6 text-slate-500">Loading skills...</p>
      ) : (
        <>
          <div className="mt-6 grid gap-4 md:grid-cols-3">
            <div>
              <label className="text-sm font-medium text-slate-700">
                Skill Name
              </label>

              <input
                type="text"
                value={newSkill.name}
                onChange={(event) =>
                  setNewSkill((previous) => ({
                    ...previous,
                    name: event.target.value,
                  }))
                }
                placeholder="e.g. Python"
                className={inputClass}
              />
            </div>

            <div>
              <label className="text-sm font-medium text-slate-700">
                Category
              </label>

              <select
                value={newSkill.category}
                onChange={(event) => {
                  const category = event.target.value as Skill["category"];

                  setNewSkill((previous) => ({
                    ...previous,
                    category,
                    proficiency: category === "technical" ? "beginner" : null,
                  }));
                }}
                className={inputClass}
              >
                <option value="technical">Technical</option>
                <option value="soft">Soft Skill</option>
              </select>
            </div>

            {newSkill.category === "technical" && (
              <div>
                <label className="text-sm font-medium text-slate-700">
                  Proficiency
                </label>

                <select
                  value={newSkill.proficiency || "beginner"}
                  onChange={(event) =>
                    setNewSkill((previous) => ({
                      ...previous,
                      proficiency: event.target.value as Skill["proficiency"],
                    }))
                  }
                  className={inputClass}
                >
                  <option value="beginner">Beginner</option>
                  <option value="intermediate">Intermediate</option>
                  <option value="advanced">Advanced</option>
                  <option value="expert">Expert</option>
                </select>
              </div>
            )}
          </div>

          <button
            type="button"
            onClick={addSkill}
            className="mt-4 inline-flex cursor-pointer items-center justify-center rounded-lg border border-indigo-600 px-5 py-2.5 font-semibold text-indigo-600 hover:bg-indigo-50"
          >
            + Add Skill
          </button>

          <div className="mt-6 space-y-6">
            <div>
              <h4 className="font-semibold text-slate-800">Technical Skills</h4>

              <div className="mt-3 space-y-2">
                {skills.map((skill, index) =>
                  skill.category === "technical" ? (
                    <div
                      key={`${skill.name}-${index}`}
                      className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-200 p-3"
                    >
                      <div className="min-w-0 flex-1">
                        <p className="font-medium text-slate-800">
                          {skill.name}
                        </p>

                        <select
                          aria-label={`${skill.name} proficiency`}
                          value={skill.proficiency || "beginner"}
                          onChange={(event) =>
                            updateProficiency(
                              index,
                              event.target.value as Skill["proficiency"],
                            )
                          }
                          className="mt-2 rounded-md border border-slate-300 px-3 py-2 text-sm"
                        >
                          <option value="beginner">Beginner</option>
                          <option value="intermediate">Intermediate</option>
                          <option value="advanced">Advanced</option>
                          <option value="expert">Expert</option>
                        </select>
                      </div>

                      <button
                        type="button"
                        onClick={() => removeSkill(index)}
                        className="cursor-pointer text-sm font-medium text-red-600 hover:text-red-700"
                      >
                        Remove
                      </button>
                    </div>
                  ) : null,
                )}

                {!skills.some((skill) => skill.category === "technical") && (
                  <p className="text-sm text-slate-500">
                    No technical skills added.
                  </p>
                )}
              </div>
            </div>

            <div>
              <h4 className="font-semibold text-slate-800">Soft Skills</h4>

              <div className="mt-3 space-y-2">
                {skills.map((skill, index) =>
                  skill.category === "soft" ? (
                    <div
                      key={`${skill.name}-${index}`}
                      className="flex items-center justify-between rounded-lg border border-slate-200 p-3"
                    >
                      <p className="font-medium text-slate-800">{skill.name}</p>

                      <button
                        type="button"
                        onClick={() => removeSkill(index)}
                        className="cursor-pointer text-sm font-medium text-red-600 hover:text-red-700"
                      >
                        Remove
                      </button>
                    </div>
                  ) : null,
                )}

                {!skills.some((skill) => skill.category === "soft") && (
                  <p className="text-sm text-slate-500">
                    No soft skills added.
                  </p>
                )}
              </div>
            </div>
          </div>

          {error && (
            <div className="mt-4 rounded-lg bg-red-50 p-4 text-sm text-red-700">
              {error}
            </div>
          )}

          {success && (
            <div className="mt-4 rounded-lg bg-green-50 p-4 text-sm text-green-700">
              {success}
            </div>
          )}

          <button
            type="button"
            onClick={handleSave}
            disabled={isSaving}
            className="mt-6 cursor-pointer rounded-lg bg-indigo-600 px-6 py-3 font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
          >
            {isSaving ? "Saving..." : "Save Skills"}
          </button>
        </>
      )}
    </section>
  );
}

export default SkillsManagement;
