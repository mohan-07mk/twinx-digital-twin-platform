import React, { useState } from 'react';
import { Cpu } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export const LoginPage: React.FC = () => {
  const { login, register } = useAuth();
  const [isRegister, setIsRegister] = useState(false);
  const [email, setEmail] = useState('');
  const [fullName, setFullName] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      if (isRegister) {
        await register(email, fullName, password);
      } else {
        await login(email, password);
      }
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Authentication failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-[#0B0F14] px-4">
      <div className="w-full max-w-md rounded-2xl border border-[#253041] bg-[#151B23] p-8 shadow-2xl">
        <div className="mb-6 flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#00D1FF]/15 ring-1 ring-[#00D1FF]/40">
            <Cpu className="h-5 w-5 text-[#00D1FF]" />
          </div>
          <div>
            <h1 className="text-xl font-bold tracking-wider text-white">
              TWIN<span className="text-[#00D1FF]">X</span>
            </h1>
            <p className="text-[11px] text-[#8B9BB0]">AI Digital Twin &amp; Predictive Diagnostics</p>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          {isRegister && (
            <div>
              <label className="mb-1 block text-xs text-[#8B9BB0]">Full Name</label>
              <input value={fullName} onChange={(e) => setFullName(e.target.value)} required className="twinx-input" placeholder="Alex Mercer" />
            </div>
          )}
          <div>
            <label className="mb-1 block text-xs text-[#8B9BB0]">Work Email</label>
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required className="twinx-input" />
          </div>
          <div>
            <label className="mb-1 block text-xs text-[#8B9BB0]">Password</label>
            <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required className="twinx-input" />
          </div>

          {error && (
            <div className="rounded-lg border border-[#FF4D4F]/40 bg-[#FF4D4F]/10 px-3 py-2 text-xs text-[#FF6B6B]">
              {error}
            </div>
          )}

          <button type="submit" disabled={loading} className="twinx-btn-primary w-full py-2.5 text-sm">
            {loading ? 'Authenticating...' : isRegister ? 'Create Engineer Account' : 'Sign In to TWINX'}
          </button>
        </form>

        <div className="mt-4 text-center text-xs text-[#8B9BB0]">
          <button onClick={() => { setIsRegister(!isRegister); setError(null); }} className="text-[#00D1FF] hover:underline">
            {isRegister ? 'Already have an account? Sign in' : 'Need an account? Register engineer profile'}
          </button>
        </div>

        <div className="mt-6 rounded-lg border border-[#253041] bg-[#0B0F14] p-3 text-[11px] text-[#8B9BB0]">
          <div className="font-semibold text-slate-300">Access Notice</div>
          <div className="mt-1 text-[10px]">
            Sign in with your administrator-provisioned credentials or register a new engineer account above.
          </div>
        </div>
      </div>
    </div>
  );
};
