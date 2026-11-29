import React, { useState } from 'react';
import { X, Sparkles } from 'lucide-react';
import { HouseholdProfile, AgeBand, CommuteMode } from '../types';

interface Props {
  isOpen: boolean;
  onClose: () => void;
  profile: HouseholdProfile;
  onSave: (p: HouseholdProfile) => void;
  onLoadDemo: () => void;
}

export const OnboardingModal: React.FC<Props> = ({
  isOpen,
  onClose,
  profile,
  onSave,
  onLoadDemo,
}) => {
  const [form, setForm] = useState<HouseholdProfile>(profile);

  if (!isOpen) return null;

  const handleMemberChange = (index: number, age: AgeBand, flag: string) => {
    const updated = [...form.members];
    updated[index] = {
      age_band: age,
      health_flags: flag === 'none' ? ['none'] : [flag],
    };
    setForm({ ...form, members: updated });
  };

  const addMember = () => {
    if (form.members.length < 8) {
      setForm({
        ...form,
        members: [...form.members, { age_band: 'child_3_6', health_flags: ['none'] }],
      });
    }
  };

  const removeMember = (index: number) => {
    if (form.members.length > 1) {
      setForm({
        ...form,
        members: form.members.filter((_, i) => i !== index),
      });
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSave(form);
    onClose();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-xs">
      <div className="bg-white rounded-3xl max-w-lg w-full max-h-[90vh] flex flex-col shadow-2xl border border-slate-100 overflow-hidden">
        {/* Header */}
        <div className="p-5 border-b border-slate-100 flex items-center justify-between">
          <div>
            <h2 className="text-lg font-bold text-slate-900">Household Profile</h2>
            <p className="text-xs text-slate-500">Stored on your device only. Coarse location, no personal data.</p>
          </div>
          <button onClick={onClose} className="p-1 text-slate-400 hover:text-slate-600 rounded-lg">
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Quick Demo Button */}
        <div className="px-5 pt-3">
          <button
            type="button"
            onClick={() => {
              onLoadDemo();
              onClose();
            }}
            className="w-full flex items-center justify-center gap-2 py-2 px-3 text-xs font-bold text-brand-800 bg-brand-50 hover:bg-brand-100 border border-brand-200 rounded-xl transition"
          >
            <Sparkles className="w-3.5 h-3.5 text-brand-600" />
            <span>Load Standard 4-Person Demo Household (Delhi Smog Day)</span>
          </button>
        </div>

        {/* Form Body */}
        <form onSubmit={handleSubmit} className="p-5 overflow-y-auto space-y-4 text-xs">
          {/* Members */}
          <div>
            <div className="flex items-center justify-between mb-2">
              <label className="font-bold text-slate-800">Family Members (Age Bands & Health)</label>
              <button
                type="button"
                onClick={addMember}
                className="text-[11px] font-semibold text-brand-600 hover:text-brand-700"
              >
                + Add Member
              </button>
            </div>
            <div className="space-y-2">
              {form.members.map((m, i) => (
                <div key={i} className="flex items-center gap-2 p-2 bg-slate-50 rounded-xl border border-slate-200">
                  <span className="font-bold text-slate-500 w-4">#{i + 1}</span>
                  <select
                    value={m.age_band}
                    onChange={(e) => handleMemberChange(i, e.target.value as AgeBand, m.health_flags[0] || 'none')}
                    className="flex-1 bg-white border border-slate-300 rounded-lg p-1.5 font-medium"
                  >
                    <option value="infant_0_2">Infant (0-2 yr)</option>
                    <option value="child_3_6">Child (3-6 yr)</option>
                    <option value="child_7_12">Child (7-12 yr)</option>
                    <option value="teen_13_17">Teen (13-17 yr)</option>
                    <option value="adult_18_59">Adult (18-59 yr)</option>
                    <option value="senior_60_plus">Senior (60+ yr)</option>
                  </select>
                  <select
                    value={m.health_flags[0] || 'none'}
                    onChange={(e) => handleMemberChange(i, m.age_band, e.target.value)}
                    className="flex-1 bg-white border border-slate-300 rounded-lg p-1.5 font-medium"
                  >
                    <option value="none">No Conditions</option>
                    <option value="asthma">Asthma</option>
                    <option value="copd">COPD</option>
                    <option value="heart_disease">Heart Condition</option>
                  </select>
                  {form.members.length > 1 && (
                    <button
                      type="button"
                      onClick={() => removeMember(i)}
                      className="text-rose-500 hover:text-rose-700 font-bold px-1"
                    >
                      ×
                    </button>
                  )}
                </div>
              ))}
            </div>
          </div>

          {/* Commute */}
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="font-bold text-slate-800 block mb-1">Primary Commute Mode</label>
              <select
                value={form.commute_mode}
                onChange={(e) => setForm({ ...form, commute_mode: e.target.value as CommuteMode })}
                className="w-full bg-slate-50 border border-slate-300 rounded-xl p-2 font-medium"
              >
                <option value="two_wheeler">Petrol Two-Wheeler / Bike</option>
                <option value="car_solo">Car (Solo Drive)</option>
                <option value="metro">Metro Transit</option>
                <option value="bus">Public Bus</option>
                <option value="bicycle">Bicycle</option>
                <option value="walk">Walk / WFH</option>
              </select>
            </div>
            <div>
              <label className="font-bold text-slate-800 block mb-1">Commute Distance (One Way)</label>
              <input
                type="number"
                min="0"
                max="100"
                value={form.commute_distance_km}
                onChange={(e) => setForm({ ...form, commute_distance_km: Number(e.target.value) })}
                className="w-full bg-slate-50 border border-slate-300 rounded-xl p-2 font-medium"
              />
            </div>
          </div>

          {/* Bedroom Dimensions */}
          <div>
            <label className="font-bold text-slate-800 block mb-1">Bedroom Dimensions (meters) for ACH Calculation</label>
            <div className="grid grid-cols-3 gap-2">
              <div>
                <span className="text-[10px] text-slate-500 block">Length (m)</span>
                <input
                  type="number"
                  step="0.5"
                  value={form.room_length_m}
                  onChange={(e) => setForm({ ...form, room_length_m: Number(e.target.value) })}
                  className="w-full bg-slate-50 border border-slate-300 rounded-xl p-1.5 font-medium"
                />
              </div>
              <div>
                <span className="text-[10px] text-slate-500 block">Width (m)</span>
                <input
                  type="number"
                  step="0.5"
                  value={form.room_width_m}
                  onChange={(e) => setForm({ ...form, room_width_m: Number(e.target.value) })}
                  className="w-full bg-slate-50 border border-slate-300 rounded-xl p-1.5 font-medium"
                />
              </div>
              <div>
                <span className="text-[10px] text-slate-500 block">Height (m)</span>
                <input
                  type="number"
                  step="0.1"
                  value={form.room_height_m}
                  onChange={(e) => setForm({ ...form, room_height_m: Number(e.target.value) })}
                  className="w-full bg-slate-50 border border-slate-300 rounded-xl p-1.5 font-medium"
                />
              </div>
            </div>
          </div>

          {/* Purifier presence */}
          <div className="flex items-center justify-between p-3 bg-slate-50 rounded-xl border border-slate-200">
            <div>
              <span className="font-bold text-slate-800 block">Do you own an air purifier?</span>
              <span className="text-[10px] text-slate-500">We will calculate optimal ACH and schedules.</span>
            </div>
            <input
              type="checkbox"
              checked={form.has_purifier}
              onChange={(e) => setForm({ ...form, has_purifier: e.target.checked, purifier_cadr_m3_per_h: e.target.checked ? 200 : 0 })}
              className="w-4 h-4 text-brand-600 rounded"
            />
          </div>

          {/* Submit Footer */}
          <div className="pt-2 flex justify-end gap-2">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 font-semibold text-slate-600 hover:bg-slate-100 rounded-xl"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-5 py-2 font-bold text-white bg-slate-900 hover:bg-slate-800 rounded-xl"
            >
              Save Profile
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
