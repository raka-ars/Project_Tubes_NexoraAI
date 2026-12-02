import React from 'react';
import { AgentTraceStep } from '../types';

interface AgentGraphDiagramProps {
  trace: AgentTraceStep[];
  statusSistem: string;
}

export const AgentGraphDiagram: React.FC<AgentGraphDiagramProps> = ({ trace, statusSistem }) => {
  const ranAgents = new Set(trace.map((t) => t.agent));
  const reviewTriggered = statusSistem === 'REVIEW_REQUIRED' || statusSistem === 'NEEDS_REVIEW';

  const nodeStyle = (active: boolean, tone: 'indigo' | 'blue' | 'amber' | 'emerald' | 'purple' | 'rose') => {
    if (!active) return 'fill-slate-50 stroke-slate-300 text-slate-400';
    switch (tone) {
      case 'indigo':
        return 'fill-indigo-50 stroke-indigo-500';
      case 'blue':
        return 'fill-blue-50 stroke-blue-500';
      case 'amber':
        return 'fill-amber-50 stroke-amber-500';
      case 'emerald':
        return 'fill-emerald-50 stroke-emerald-500';
      case 'purple':
        return 'fill-purple-50 stroke-purple-500';
      case 'rose':
        return 'fill-rose-50 stroke-rose-500';
    }
  };

  return (
    <div className="w-full overflow-x-auto rounded-xl border border-slate-200 bg-white p-4">
      <svg viewBox="0 0 820 310" className="w-full min-w-[680px] h-auto">
        <defs>
          <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#64748b" />
          </marker>
          <marker id="arrow-dashed" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#94a3b8" />
          </marker>
        </defs>

        {/* Edges */}
        <line x1="95" y1="155" x2="175" y2="155" stroke="#64748b" strokeWidth="2" markerEnd="url(#arrow)" />

        {/* Supervisor <-> Specialists */}
        <path d="M 280 120 Q 345 48 410 52" fill="none" stroke="#3b82f6" strokeWidth="2" markerEnd="url(#arrow)" />
        <path d="M 295 140 Q 355 110 410 115" fill="none" stroke="#f59e0b" strokeWidth="2" markerEnd="url(#arrow)" />
        <path d="M 295 170 Q 355 190 410 185" fill="none" stroke="#10b981" strokeWidth="2" markerEnd="url(#arrow)" />
        <path d="M 280 190 Q 345 255 410 255" fill="none" stroke="#a855f7" strokeWidth="2" markerEnd="url(#arrow)" />

        {/* Specialists -> End / Review */}
        <line x1="600" y1="52" x2="690" y2="120" stroke="#94a3b8" strokeWidth="1.5" strokeDasharray="5 4" markerEnd="url(#arrow-dashed)" />
        <line x1="600" y1="115" x2="690" y2="145" stroke="#94a3b8" strokeWidth="1.5" strokeDasharray="5 4" markerEnd="url(#arrow-dashed)" />
        <line x1="600" y1="185" x2="690" y2="165" stroke="#94a3b8" strokeWidth="1.5" strokeDasharray="5 4" markerEnd="url(#arrow-dashed)" />
        <line x1="600" y1="255" x2="690" y2="180" stroke="#a855f7" strokeWidth="2" markerEnd="url(#arrow)" />

        {/* Review Gate */}
        <line x1="238" y1="195" x2="238" y2="250" stroke="#f43f5e" strokeWidth="1.6" strokeDasharray="4 4" markerEnd="url(#arrow-dashed)" />

        {/* START */}
        <circle cx="58" cy="155" r="32" className="fill-slate-900" />
        <text x="58" y="159" textAnchor="middle" className="fill-white text-[12px] font-bold">START</text>

        {/* Supervisor */}
        <rect x="178" y="115" width="122" height="78" rx="14" strokeWidth="2.2" className={nodeStyle(true, 'indigo')} />
        <text x="239" y="148" textAnchor="middle" className="fill-indigo-950 text-[13px] font-bold">Supervisor</text>
        <text x="239" y="166" textAnchor="middle" className="fill-indigo-700 text-[10px]">Orkestrator LangGraph</text>

        {/* Review Gate */}
        <rect x="178" y="253" width="122" height="44" rx="10" strokeWidth="1.8" className={nodeStyle(reviewTriggered, 'rose')} />
        <text x="239" y="279" textAnchor="middle" className="fill-slate-700 text-[11px] font-semibold">Review Gate</text>

        {/* Agent 1 */}
        <rect x="415" y="25" width="185" height="50" rx="12" strokeWidth="2" className={nodeStyle(ranAgents.has('Agent 1: Data Analyst'), 'blue')} />
        <text x="507" y="47" textAnchor="middle" className="fill-slate-900 text-[12px] font-bold">Agent 1: Data Analyst</text>
        <text x="507" y="63" textAnchor="middle" className="fill-slate-600 text-[10px]">LangChain RunnableLambda</text>

        {/* Agent 3 */}
        <rect x="415" y="92" width="185" height="50" rx="12" strokeWidth="2" className={nodeStyle(ranAgents.has('Agent 3: Economic Analyst'), 'amber')} />
        <text x="507" y="114" textAnchor="middle" className="fill-slate-900 text-[12px] font-bold">Agent 3: Economic Analyst</text>
        <text x="507" y="130" textAnchor="middle" className="fill-slate-600 text-[10px]">Makro BI/BPS & Komoditas</text>

        {/* Agent 2 */}
        <rect x="415" y="160" width="185" height="50" rx="12" strokeWidth="2" className={nodeStyle(ranAgents.has('Agent 2: Revenue Forecaster'), 'emerald')} />
        <text x="507" y="182" textAnchor="middle" className="fill-slate-900 text-[12px] font-bold">Agent 2: Revenue Forecaster</text>
        <text x="507" y="198" textAnchor="middle" className="fill-slate-600 text-[10px]">Linear / Random Forest / XGBoost</text>

        {/* Agent 4 */}
        <rect x="415" y="228" width="185" height="50" rx="12" strokeWidth="2" className={nodeStyle(ranAgents.has('Agent 4: Business Advisor'), 'purple')} />
        <text x="507" y="250" textAnchor="middle" className="fill-slate-900 text-[12px] font-bold">Agent 4: Business Advisor</text>
        <text x="507" y="266" textAnchor="middle" className="fill-slate-600 text-[10px]">Groq LLM Reasoning</text>

        {/* END */}
        <circle cx="725" cy="155" r="32" className="fill-emerald-600" />
        <text x="725" y="159" textAnchor="middle" className="fill-white text-[12px] font-bold">DASHBOARD</text>
      </svg>
    </div>
  );
};
