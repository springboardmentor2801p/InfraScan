import React, { Component, useEffect, useRef, useState } from 'react';
import { Bot, X, Send, Sparkles, Power, AlertCircle, Minimize2 } from 'lucide-react';
import { UserProfile } from '../../types';

interface InfraBotStatus {
  enabled: boolean;
  env_enabled: boolean;
  runtime_enabled: boolean;
  llm_configured: boolean;
  provider: string;
  model: string;
  mode: 'llm' | 'offline-guidance' | 'disabled' | string;
  message: string;
}

interface ChatMessage {
  id: string;
  sender: 'user' | 'bot';
  text: string;
  mode?: string;
}

interface Props {
  currentUser: UserProfile;
  activeTab: string;
  selectedAssetName?: string;
}

class InfraBotErrorBoundary extends Component<
  { children: React.ReactNode },
  { hasError: boolean }
> {
  constructor(props: { children: React.ReactNode }) {
    super(props);
    this.state = { hasError: false };
  }
  static getDerivedStateFromError() {
    return { hasError: true };
  }
  render() {
    if (this.state.hasError) {
      return null;
    }
    return this.props.children;
  }
}

const ROLE_STARTER_PROMPTS: Record<string, string[]> = {
  CIVIL_ENGINEER: [
    'Explain PE engineering review workflow',
    'Show ACI 224R-01 crack width limits',
    'Explain asset-aware model routing',
    'How does Grad-CAM work?'
  ],
  INSPECTOR: [
    "Explain the Inspector's complete inspection workflow",
    'What image quality checks are performed?',
    'Explain asset-aware model routing',
    'Explain crack geometry & scale calibration'
  ],
  MAINTENANCE_ENGINEER: [
    'Explain Maintenance Engineer responsibilities',
    'How do work orders and repair photos work?',
    'Show ACI 224R-01 crack width limits',
    'Summarize the 5 RBAC roles'
  ],
  MANAGER: [
    'Explain Infrastructure Manager responsibilities',
    'Summarize the 5 RBAC roles',
    'Explain damage progression and reports',
    'Explain asset-aware model routing'
  ],
  ADMIN: [
    'Explain Administrator permissions and audit health',
    'How does AI Model Registry promote & rollback work?',
    'Summarize the 5 RBAC roles',
    'Explain model architectures and metrics'
  ]
};

const getRoleStarterPrompts = (role: string): string[] =>
  ROLE_STARTER_PROMPTS[role] || ROLE_STARTER_PROMPTS.CIVIL_ENGINEER;

const InfraBotInner: React.FC<Props> = ({ currentUser, activeTab, selectedAssetName }) => {
  const buildEnabled = (import.meta as any).env?.VITE_ENABLE_INFRABOT !== 'false';
  const [isOpen, setIsOpen] = useState(false);
  const [isDismissed, setIsDismissed] = useState(false);
  const [status, setStatus] = useState<InfraBotStatus | null>(null);
  const [statusFailed, setStatusFailed] = useState(false);
  const [input, setInput] = useState('');
  const [isSending, setIsSending] = useState(false);
  const [suggestions, setSuggestions] = useState<string[]>(() => getRoleStarterPrompts(currentUser.role));
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: 'welcome',
      sender: 'bot',
      text: `Hi ${currentUser.name.split(' ')[0]}, I am InfraBot — an optional read-only assistant for InfraScan guidance (workflows, RBAC permissions, ACI 224R-01 criteria, AI model routing, and Grad-CAM). Core InfraScan tools work independently even if InfraBot is closed or disabled.`
    }
  ]);

  const listEndRef = useRef<HTMLDivElement | null>(null);

  const authHeaders = () => {
    const token =
      localStorage.getItem('infrascan_jwt_token') ||
      new URLSearchParams(window.location.search).get('token') ||
      '';
    const h: Record<string, string> = { 'Content-Type': 'application/json' };
    if (token) h['Authorization'] = `Bearer ${token}`;
    return h;
  };

  const loadStatus = async () => {
    if (!buildEnabled) return;
    try {
      const res = await fetch('/api/infrabot/status');
      if (!res.ok) {
        setStatusFailed(true);
        return;
      }
      const data: InfraBotStatus = await res.json();
      setStatus(data);
      setStatusFailed(false);
    } catch {
      setStatusFailed(true);
    }
  };

  useEffect(() => {
    loadStatus();
    setSuggestions(getRoleStarterPrompts(currentUser.role));
  }, [currentUser.id, currentUser.role]);

  useEffect(() => {
    if (isOpen) {
      listEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }
  }, [messages, isOpen]);

  if (!buildEnabled) return null;
  if (status && !status.env_enabled) return null;
  if (status && !status.runtime_enabled && currentUser.role !== 'ADMIN') return null;
  if (isDismissed) return null;

  const sendMessage = async (textToSend?: string) => {
    const query = (textToSend ?? input).trim();
    if (!query || isSending) return;

    const userMsg: ChatMessage = { id: `u-${Date.now()}`, sender: 'user', text: query };
    setMessages((prev) => [...prev, userMsg]);
    if (!textToSend) setInput('');
    setIsSending(true);

    try {
      const res = await fetch('/api/infrabot/chat', {
        method: 'POST',
        headers: authHeaders(),
        body: JSON.stringify({
          message: query,
          context: {
            activeTab,
            assetName: selectedAssetName,
            role: currentUser.role
          }
        })
      });

      if (!res.ok) {
        setMessages((prev) => [
          ...prev,
          {
            id: `b-${Date.now()}`,
            sender: 'bot',
            mode: 'error',
            text: `InfraBot endpoint returned status ${res.status}. Core InfraScan features continue operating normally.`
          }
        ]);
        return;
      }

      const data = await res.json();
      setMessages((prev) => [
        ...prev,
        {
          id: `b-${Date.now()}`,
          sender: 'bot',
          mode: data.mode,
          text: data.reply || 'InfraBot received an empty response.'
        }
      ]);
      if (Array.isArray(data.suggestions) && data.suggestions.length > 0) {
        setSuggestions(data.suggestions);
      }
    } catch {
      setMessages((prev) => [
        ...prev,
        {
          id: `b-${Date.now()}`,
          sender: 'bot',
          mode: 'error',
          text: 'InfraBot assistant is temporarily unavailable. All core InfraScan inspections, uploads, reports, and maintenance workflows remain unaffected.'
        }
      ]);
    } finally {
      setIsSending(false);
    }
  };

  const handleToggleRuntime = async () => {
    if (currentUser.role !== 'ADMIN' || !status) return;
    try {
      const res = await fetch('/api/infrabot/toggle', {
        method: 'POST',
        headers: authHeaders(),
        body: JSON.stringify({ enabled: !status.runtime_enabled })
      });
      if (res.ok) {
        const updated: InfraBotStatus = await res.json();
        setStatus(updated);
      }
    } catch {
      // Fail quietly so Admin dashboard is never interrupted
    }
  };

  if (!isOpen) {
    return (
      <div className="fixed bottom-5 right-5 z-40 flex items-center gap-1.5 print:hidden">
        <button
          type="button"
          onClick={() => {
            setIsOpen(true);
            loadStatus();
          }}
          title="Open optional InfraBot Assistant"
          className="flex items-center gap-2 px-3.5 py-2.5 rounded-full bg-slate-900 hover:bg-slate-800 border border-sky-500/40 text-slate-100 shadow-xl text-xs font-semibold transition-all"
        >
          <Bot className="w-4 h-4 text-sky-400" />
          <span>InfraBot</span>
          <span className="px-1.5 py-0.5 rounded-full text-[9px] font-bold uppercase tracking-wider bg-sky-950 text-sky-300 border border-sky-700/50">
            Optional
          </span>
        </button>
        <button
          type="button"
          onClick={() => setIsDismissed(true)}
          title="Hide InfraBot for this session"
          aria-label="Hide InfraBot"
          className="p-2 rounded-full bg-slate-900/90 hover:bg-slate-800 border border-slate-700 text-slate-400 hover:text-slate-200 shadow-lg"
        >
          <X className="w-3.5 h-3.5" />
        </button>
      </div>
    );
  }

  return (
    <div className="fixed bottom-5 right-5 z-40 w-[360px] max-w-[calc(100vw-2rem)] rounded-2xl bg-slate-900 border border-slate-700/80 shadow-2xl flex flex-col overflow-hidden print:hidden">
      {/* Header */}
      <div className="px-4 py-3 bg-slate-950/90 border-b border-slate-800 flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <div className="p-1.5 rounded-lg bg-sky-500/15 border border-sky-500/30 text-sky-400">
            <Bot className="w-4 h-4" />
          </div>
          <div>
            <div className="text-xs font-bold text-white flex items-center gap-1.5">
              <span>InfraBot Assistant</span>
              <span className="text-[9px] px-1.5 py-0.5 rounded bg-slate-800 text-slate-300 font-medium">
                Optional Add-on
              </span>
            </div>
            <div className="text-[10px] text-slate-400">
              {statusFailed
                ? 'Chatbot offline · Main app active'
                : !status?.enabled
                ? 'Disabled by Admin'
                : status.llm_configured
                ? `Connected (${status.provider})`
                : 'Offline Documentation Mode · Read-Only'}
            </div>
          </div>
        </div>

        <div className="flex items-center gap-1">
          {currentUser.role === 'ADMIN' && status && (
            <button
              type="button"
              onClick={handleToggleRuntime}
              title={status.runtime_enabled ? 'Disable InfraBot for users' : 'Enable InfraBot'}
              className={`p-1.5 rounded-lg border text-[10px] flex items-center gap-1 ${
                status.runtime_enabled
                  ? 'bg-emerald-950/60 border-emerald-700/60 text-emerald-300 hover:bg-emerald-900/60'
                  : 'bg-rose-950/60 border-rose-700/60 text-rose-300 hover:bg-rose-900/60'
              }`}
            >
              <Power className="w-3 h-3" />
            </button>
          )}
          <button
            type="button"
            onClick={() => setIsOpen(false)}
            title="Minimize InfraBot"
            aria-label="Minimize InfraBot"
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800"
          >
            <Minimize2 className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* Friendly Non-Blocking Status Banner (only shown when disabled or unreachable) */}
      {(statusFailed || (status && !status.enabled)) && (
        <div className="px-3.5 py-2 bg-slate-950/60 border-b border-slate-800 flex items-start gap-2 text-[10px] text-slate-300">
          <AlertCircle className="w-3.5 h-3.5 text-sky-400 shrink-0 mt-0.5" />
          <span>
            {statusFailed
              ? 'InfraBot service is unreachable. Core InfraScan modules work independently.'
              : status?.message}
          </span>
        </div>
      )}

      {/* Messages */}
      <div className="p-3.5 space-y-3 h-72 overflow-y-auto bg-slate-900/95">
        {messages.map((m) => (
          <div
            key={m.id}
            className={`flex ${m.sender === 'user' ? 'justify-end' : 'justify-start'}`}
          >
            <div
              className={`max-w-[85%] rounded-xl px-3 py-2 text-xs whitespace-pre-line leading-relaxed ${
                m.sender === 'user'
                  ? 'bg-sky-600 text-white'
                  : 'bg-slate-800 border border-slate-700 text-slate-200'
              }`}
            >
              {m.text}
            </div>
          </div>
        ))}
        <div ref={listEndRef} />
      </div>

      {/* Quick Prompts */}
      <div className="px-3 py-2 border-t border-slate-800 bg-slate-950/50 flex flex-wrap gap-1.5">
        {suggestions.slice(0, 3).map((s) => (
          <button
            key={s}
            type="button"
            onClick={() => sendMessage(s)}
            disabled={isSending || (status ? !status.enabled : false)}
            className="px-2 py-1 rounded-md bg-slate-800 hover:bg-slate-700 text-[10px] text-sky-300 border border-slate-700/80 transition-colors flex items-center gap-1 disabled:opacity-40"
          >
            <Sparkles className="w-2.5 h-2.5" />
            <span className="truncate max-w-[140px]">{s}</span>
          </button>
        ))}
      </div>

      {/* Input */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          sendMessage();
        }}
        className="p-3 bg-slate-950 border-t border-slate-800 flex items-center gap-2"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          disabled={status ? !status.enabled : false}
          placeholder={
            status && !status.enabled
              ? 'InfraBot is disabled...'
              : 'Ask about cracks, ACI 224R, models...'
          }
          className="flex-1 bg-slate-900 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-sky-500 disabled:opacity-50"
        />
        <button
          type="submit"
          disabled={isSending || !input.trim() || (status ? !status.enabled : false)}
          className="p-2 rounded-lg bg-sky-600 hover:bg-sky-500 text-white disabled:opacity-40 transition-colors"
          title="Send question"
        >
          <Send className="w-3.5 h-3.5" />
        </button>
      </form>
    </div>
  );
};

export const InfraBotWidget: React.FC<Props> = (props) => (
  <InfraBotErrorBoundary>
    <InfraBotInner {...props} />
  </InfraBotErrorBoundary>
);
