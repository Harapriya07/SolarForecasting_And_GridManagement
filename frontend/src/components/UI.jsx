import{ArrowUpRight,ArrowDownRight,Minus,Info,ChevronRight}from'lucide-react';
export function PageIntro({eyebrow,title,desc,actions}){return <div className="page-intro"><div><div className="eyebrow">{eyebrow}</div><h2>{title}</h2><p>{desc}</p></div>{actions&&<div className="intro-actions">{actions}</div>}</div>}
export function KPI({label,value,unit,meta,icon:Icon,tone='lime'}){return <div className="kpi card"><div className="kpi-top"><span>{label}</span><span className={`kpi-icon ${tone}`}><Icon size={18}/></span></div><div className="kpi-value">{value}<small>{unit}</small></div><div className="kpi-meta">{meta}</div></div>}
export function Panel({title,sub,action,children,className=''}){return <section className={`panel card ${className}`}><div className="panel-head"><div><h3>{title}</h3>{sub&&<p>{sub}</p>}</div>{action}</div>{children}</section>}
export function Status({value}){let cls=value?.toLowerCase().includes('high')?'high':value?.toLowerCase().includes('low')?'low':value?.toLowerCase().includes('export')?'export':value?.toLowerCase().includes('import')?'import':'medium';return <span className={`status ${cls}`}>{value}</span>}
export function Select({label,value,onChange,options}){return <label className="filter"><span>{label}</span><select value={value} onChange={e=>onChange(e.target.value)}>{options.map(o=><option key={o.value} value={o.value}>{o.label}</option>)}</select></label>}
export function EmptyNote({children}){return <div className="empty-note"><Info size={16}/>{children}</div>}
export function ApiState({ loading, error, onRetry, children }) {
  if (loading) return <div className="empty-note">Loading data from SolarGrid API...</div>;
  if (error) return <div className="empty-note">
    <span>{error}</span>
    {onRetry && <button onClick={onRetry}>Retry</button>}
  </div>;
  if (!children || (Array.isArray(children) && children.length === 0)) {
    return <div className="empty-note">No records found for this selection.</div>;
  }
  return children;
}
