export interface HingeExtrasState {
  pronouns: string;
  hometown: string;
  heightCm: string;
  educationLevel: string;
  languages: string;
  drinking: string;
  smoking: string;
  exercise: string;
  pets: string;
  familyPlans: string;
}

export const EMPTY_HINGE_EXTRAS: HingeExtrasState = {
  pronouns: "",
  hometown: "",
  heightCm: "",
  educationLevel: "",
  languages: "",
  drinking: "",
  smoking: "",
  exercise: "",
  pets: "",
  familyPlans: "",
};

const HEIGHT_OPTIONS: { cm: number; label: string }[] = Array.from({ length: 48 }, (_, idx) => {
  const cm = 148 + idx;
  const totalIn = Math.round(cm / 2.54);
  const ft = Math.floor(totalIn / 12);
  const inches = totalIn % 12;
  return { cm, label: `${ft}'${inches}" (${cm} cm)` };
});

export function HingeSetupFields({
  value,
  onChange,
}: {
  value: HingeExtrasState;
  onChange: (next: HingeExtrasState) => void;
}) {
  const setField = (key: keyof HingeExtrasState, val: string) =>
    onChange({ ...value, [key]: val });

  return (
    <div className="space-y-4">
      <div className="grid sm:grid-cols-3 gap-3">
        <div>
          <label className="block text-[13px] font-medium text-ink mb-1.5">Pronouns</label>
          <select
            value={value.pronouns}
            onChange={(e) => setField("pronouns", e.target.value)}
            className="w-full rounded-control border border-border bg-canvas px-3 py-2 text-sm text-ink"
          >
            <option value="">Select (optional)</option>
            <option value="she/her">she/her</option>
            <option value="he/him">he/him</option>
            <option value="they/them">they/them</option>
            <option value="she/they">she/they</option>
            <option value="he/they">he/they</option>
          </select>
        </div>

        <div>
          <label className="block text-[13px] font-medium text-ink mb-1.5">Height</label>
          <select
            value={value.heightCm}
            onChange={(e) => setField("heightCm", e.target.value)}
            className="w-full rounded-control border border-border bg-canvas px-3 py-2 text-sm text-ink"
          >
            <option value="">Select height</option>
            {HEIGHT_OPTIONS.map((opt) => (
              <option key={opt.cm} value={String(opt.cm)}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-[13px] font-medium text-ink mb-1.5">Hometown</label>
          <input
            type="text"
            value={value.hometown}
            onChange={(e) => setField("hometown", e.target.value)}
            placeholder="Where you grew up"
            className="w-full rounded-control border border-border bg-canvas px-3 py-2 text-sm text-ink"
          />
        </div>
      </div>

      <div className="grid sm:grid-cols-2 gap-3">
        <div>
          <label className="block text-[13px] font-medium text-ink mb-1.5">Education</label>
          <input
            type="text"
            value={value.educationLevel}
            onChange={(e) => setField("educationLevel", e.target.value)}
            placeholder="e.g. M.Des / B.Tech / Journalism"
            className="w-full rounded-control border border-border bg-canvas px-3 py-2 text-sm text-ink"
          />
        </div>
        <div>
          <label className="block text-[13px] font-medium text-ink mb-1.5">Languages spoken</label>
          <input
            type="text"
            value={value.languages}
            onChange={(e) => setField("languages", e.target.value)}
            placeholder="e.g. English, Tamil, Hindi"
            className="w-full rounded-control border border-border bg-canvas px-3 py-2 text-sm text-ink"
          />
        </div>
      </div>

      <div className="grid sm:grid-cols-3 gap-3">
        <div>
          <label className="block text-[13px] font-medium text-ink mb-1.5">Drinking</label>
          <select
            value={value.drinking}
            onChange={(e) => setField("drinking", e.target.value)}
            className="w-full rounded-control border border-border bg-canvas px-3 py-2 text-sm text-ink"
          >
            <option value="">Prefer not to say</option>
            <option value="Socially">Socially</option>
            <option value="Rarely">Rarely</option>
            <option value="No">No</option>
          </select>
        </div>
        <div>
          <label className="block text-[13px] font-medium text-ink mb-1.5">Smoking</label>
          <select
            value={value.smoking}
            onChange={(e) => setField("smoking", e.target.value)}
            className="w-full rounded-control border border-border bg-canvas px-3 py-2 text-sm text-ink"
          >
            <option value="">Prefer not to say</option>
            <option value="No">No</option>
            <option value="Socially">Socially</option>
            <option value="Yes">Yes</option>
          </select>
        </div>
        <div>
          <label className="block text-[13px] font-medium text-ink mb-1.5">Family plans</label>
          <select
            value={value.familyPlans}
            onChange={(e) => setField("familyPlans", e.target.value)}
            className="w-full rounded-control border border-border bg-canvas px-3 py-2 text-sm text-ink"
          >
            <option value="">Open / Not specified</option>
            <option value="Wants kids">Wants kids</option>
            <option value="Open to kids">Open to kids</option>
            <option value="Doesn't want kids">Doesn&apos;t want kids</option>
            <option value="Not sure yet">Not sure yet</option>
          </select>
        </div>
      </div>

      <div className="grid sm:grid-cols-2 gap-3">
        <div>
          <label className="block text-[13px] font-medium text-ink mb-1.5">Exercise / Movement</label>
          <select
            value={value.exercise}
            onChange={(e) => setField("exercise", e.target.value)}
            className="w-full rounded-control border border-border bg-canvas px-3 py-2 text-sm text-ink"
          >
            <option value="">Optional</option>
            <option value="Daily">Daily</option>
            <option value="Active (3-4x/week)">Active (3–4x/week)</option>
            <option value="Sometimes">Sometimes</option>
            <option value="Long walks count">Long walks count</option>
          </select>
        </div>
        <div>
          <label className="block text-[13px] font-medium text-ink mb-1.5">Pets</label>
          <select
            value={value.pets}
            onChange={(e) => setField("pets", e.target.value)}
            className="w-full rounded-control border border-border bg-canvas px-3 py-2 text-sm text-ink"
          >
            <option value="">Optional</option>
            <option value="Dog person">Dog person</option>
            <option value="Cat person">Cat person</option>
            <option value="Likes both">Likes dogs &amp; cats</option>
            <option value="No pets">No pets</option>
          </select>
        </div>
      </div>
    </div>
  );
}
