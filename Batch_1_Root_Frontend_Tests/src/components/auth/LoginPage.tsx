import React, { useState } from 'react';
import { Shield, Mail, Lock, ArrowRight, AlertCircle, Eye, EyeOff } from 'lucide-react';
import { apiClient } from '../../services/apiClient';
import { UserProfile } from '../../types';
import { ForgotPasswordModal } from './ForgotPasswordModal';

interface Props {
  onLoginSuccess: (user: UserProfile) => void;
  onNavigateToRegister: () => void;
}

export const LoginPage: React.FC<Props> = ({ onLoginSuccess, onNavigateToRegister }) => {
  // Empty email and password fields by default as required by specification
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(true);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successNotice, setSuccessNotice] = useState<string | null>(null);
  const [isForgotModalOpen, setIsForgotModalOpen] = useState(false);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email || !password) {
      setError('Please enter both your registered agency email and password.');
      return;
    }

    try {
      setIsLoading(true);
      setError(null);
      const user = await apiClient.login(email.trim(), password);
      onLoginSuccess(user);
    } catch (err: any) {
      setError(err.message || 'Authentication failed. Please verify credentials.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 flex flex-col justify-center items-center p-4 relative overflow-hidden">
      {/* Background architectural grid pattern */}
      <div className="absolute inset-0 bg-[linear-gradient(to_right,#1e293b_1px,transparent_1px),linear-gradient(to_bottom,#1e293b_1px,transparent_1px)] bg-[size:4rem_4rem] [mask-image:radial-gradient(ellipse_60%_50%_at_50%_50%,#000_70%,transparent_100%)] opacity-30" />

      <div className="w-full max-w-md relative z-10 my-8">
        {/* Main heading must be exactly InfraScan with no subtitle beneath it */}
        <div className="text-center mb-6">
          <div className="inline-flex items-center justify-center p-3 bg-sky-500/10 border border-sky-500/20 rounded-2xl mb-3 shadow-lg shadow-sky-500/5">
            <Shield className="w-8 h-8 text-sky-400" />
          </div>
          <h1 className="text-3xl font-extrabold text-white tracking-tight">InfraScan</h1>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-6 md:p-8 shadow-2xl backdrop-blur-md">
          {successNotice && (
            <div className="mb-4 p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 text-xs">
              {successNotice}
            </div>
          )}

          {error && (
            <div className="mb-4 p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-400 text-xs flex items-center gap-2.5">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleLogin} className="space-y-4">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Agency Email</label>
              <div className="relative">
                <Mail className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="name@infrascan.gov"
                  className="w-full bg-slate-950/60 border border-slate-700/80 rounded-xl pl-10 pr-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-sky-500 transition-colors"
                />
              </div>
            </div>

            <div>
              <div className="flex items-center justify-between mb-1.5">
                <label className="text-xs font-medium text-slate-300">Account Password</label>
                <button
                  type="button"
                  onClick={() => setIsForgotModalOpen(true)}
                  className="text-xs text-sky-400 hover:text-sky-300 transition-colors"
                >
                  Forgot password?
                </button>
              </div>
              <div className="relative">
                <Lock className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                <input
                  type={showPassword ? 'text' : 'password'}
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••••••"
                  className="w-full bg-slate-950/60 border border-slate-700/80 rounded-xl pl-10 pr-10 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-sky-500 transition-colors"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-3 top-3 text-slate-400 hover:text-white"
                >
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            <div className="flex items-center justify-between text-xs pt-1">
              <label className="flex items-center gap-2 cursor-pointer text-slate-400 select-none">
                <input
                  type="checkbox"
                  checked={rememberMe}
                  onChange={(e) => setRememberMe(e.target.checked)}
                  className="rounded bg-slate-800 border-slate-700 text-sky-500 focus:ring-0"
                />
                <span>Remember session token</span>
              </label>
            </div>

            {/* Quick Select Agency Persona */}
            <div className="pt-1">
              <span className="text-[11px] text-slate-400 block mb-1.5 font-medium">Quick Select Agency Persona (5 Roles):</span>
              <div className="grid grid-cols-2 gap-1.5 text-[11px]">
                <button
                  type="button"
                  onClick={() => { setEmail('marcus.vance@infrascan.gov'); setPassword('InfraScan2026!'); }}
                  className="px-2 py-1.5 bg-slate-800/80 hover:bg-slate-700 text-sky-300 rounded-lg border border-slate-700/80 text-left truncate transition-colors flex items-center gap-1.5"
                  title="Dr. Marcus Vance, PE, SE (Civil Engineer)"
                >
                  <span>👷</span>
                  <span className="truncate">Civil Engineer</span>
                </button>
                <button
                  type="button"
                  onClick={() => { setEmail('sarah.lin@infrascan.gov'); setPassword('InfraScan2026!'); }}
                  className="px-2 py-1.5 bg-slate-800/80 hover:bg-slate-700 text-emerald-300 rounded-lg border border-slate-700/80 text-left truncate transition-colors flex items-center gap-1.5"
                  title="Sarah Lin, CWI (Infrastructure Inspector)"
                >
                  <span>🔍</span>
                  <span className="truncate">Inspector</span>
                </button>
                <button
                  type="button"
                  onClick={() => { setEmail('carlos.rodriguez@infrascan.gov'); setPassword('InfraScan2026!'); }}
                  className="px-2 py-1.5 bg-slate-800/80 hover:bg-slate-700 text-amber-300 rounded-lg border border-slate-700/80 text-left truncate transition-colors flex items-center gap-1.5"
                  title="Carlos Rodriguez (Maintenance Engineer)"
                >
                  <span>🛠️</span>
                  <span className="truncate">Maintenance</span>
                </button>
                <button
                  type="button"
                  onClick={() => { setEmail('elena.rostova@infrascan.gov'); setPassword('InfraScan2026!'); }}
                  className="px-2 py-1.5 bg-slate-800/80 hover:bg-slate-700 text-purple-300 rounded-lg border border-slate-700/80 text-left truncate transition-colors flex items-center gap-1.5"
                  title="Elena Rostova (Infrastructure Manager)"
                >
                  <span>📊</span>
                  <span className="truncate">Manager</span>
                </button>
                <button
                  type="button"
                  onClick={() => { setEmail('david.chen@infrascan.gov'); setPassword('InfraScan2026!'); }}
                  className="col-span-2 px-2 py-1.5 bg-slate-800/80 hover:bg-slate-700 text-rose-300 rounded-lg border border-slate-700/80 text-left truncate transition-colors flex items-center justify-center gap-1.5"
                  title="David Chen (Administrator)"
                >
                  <span>🛡️</span>
                  <span className="truncate">Administrator (System & AI Governance)</span>
                </button>
              </div>
            </div>

            <button
              type="submit"
              disabled={isLoading}
              className="w-full py-3 px-4 bg-sky-500 hover:bg-sky-400 text-white font-semibold text-sm rounded-xl transition-all shadow-lg shadow-sky-500/20 flex items-center justify-center gap-2 disabled:opacity-50 mt-2"
            >
              {isLoading ? 'Authenticating...' : 'Sign In to Workspace'}
              <ArrowRight className="w-4 h-4" />
            </button>
          </form>

          <div className="mt-6 pt-4 border-t border-slate-800/80 text-center">
            <p className="text-xs text-slate-400">
              Need a new civil infrastructure account?{' '}
              <button
                type="button"
                onClick={onNavigateToRegister}
                className="font-medium text-sky-400 hover:text-sky-300 transition-colors"
              >
                Register Account
              </button>
            </p>
          </div>
        </div>
      </div>

      <ForgotPasswordModal
        isOpen={isForgotModalOpen}
        onClose={() => setIsForgotModalOpen(false)}
        onSuccess={(msg) => setSuccessNotice(msg)}
      />
    </div>
  );
};
