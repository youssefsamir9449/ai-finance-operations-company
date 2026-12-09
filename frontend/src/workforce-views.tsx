import React, { useMemo, useState } from 'react';
import {
  WF_AGENTS, WF_DEPTS, WF_RULES, WF_IDENTITY_ATTRS, WF_SEPARATION, WF_DRIFT,
  type WfAgent, type WfDept,
} from './workforce';
import { AGENTS, ROLES } from './blueprint';

const L = ({ children }: { children: React.ReactNode }) => (
  <span dir="ltr" className="hq-ltr">
    {children}
  </span>
);

const deptAr = (id: WfDept) => WF_DEPTS.find((d) => d.id === id)?.ar ?? id;
const roleEn = (id: string) => ROLES.find((r) => r.id === id)?.en ?? '';
const specById = (id: string) => WF_AGENTS.find((a) => a.id === id);

/* سطر تفصيل: عنوان + محتوى (نص أو قائمة) */
function Field({ label, text, list }: { label: string; text?: string; list?: string[] }) {
  const hasList = !!list && list.length > 0;
  if (!hasList && !text) {
    return (
      <div className="hq-wf-field" data-empty="1">
        <span className="hq-wf-f-label">{label}</span>
        <span className="hq-wf-f-none">غير مذكور في الوثيقة</span>
      </div>
    );
  }
  return (
    <div className="hq-wf-field">
      <span className="hq-wf-f-label">{label}</span>
      {hasList ? (
        <ul className="hq-wf-f-list">
          {list!.map((x, i) => (
            <li key={i}>{x}</li>
          ))}
        </ul>
      ) : (
        <p className="hq-wf-f-text">{text}</p>
      )}
    </div>
  );
}

function AgentRow({ a, open, onToggle }: { a: WfAgent; open: boolean; onToggle: () => void }) {
  return (
    <li className="hq-wf-agent" data-open={open ? '1' : undefined}>
      <button type="button" className="hq-wf-head" onClick={onToggle} aria-expanded={open}>
        <span className="hq-wf-id">{a.id}</span>
        <span className="hq-wf-name">{a.name}</span>
        <span className="hq-wf-rep">
          يتبع <L>{a.reportsTo}</L>
        </span>
        {a.priority ? <span className="hq-wf-prio">{a.priority}</span> : null}
        <span className="hq-wf-caret" aria-hidden="true">
          {open ? '−' : '+'}
        </span>
      </button>

      {open && (
        <div className="hq-wf-body">
          <div className="hq-wf-grid">
            <Field label="المسمى الوظيفي" text={a.title} />
            <Field label="يتبع" text={a.reportsTo} />
            <Field label="مباشرين تحت إيده" text={a.directReports} />
            <Field label="الأولوية" text={a.priority} />
          </div>

          <Field label="المهمة (Mission)" text={a.mission} />
          <Field label="المسؤوليات" list={a.responsibilities} text={a.responsibilitiesProse} />
          <Field label="المدخلات" list={a.inputs} text={a.inputsProse} />
          <Field label="المخرجات" list={a.outputs} text={a.outputsProse} />
          <Field label="الأدوات المسموحة" list={a.tools} text={a.toolsProse} />
          <Field label="صلاحية القرار" text={a.authority} />
          <Field label="أفعال ممنوعة" text={a.prohibitions} />
          <Field label="قواعد التصعيد" text={a.escalation} />
          <Field label="مؤشرات الأداء (KPIs)" list={a.kpis} text={a.kpisProse} />
          <Field label="يتنسّق مع" text={a.coordinatesWith} />
          <Field label="قيود" text={a.restrictions} />
          <Field label="استقلال / إشراف" text={a.independence} />
        </div>
      )}
    </li>
  );
}

export function WorkforceView() {
  const [dept, setDept] = useState<WfDept | 'all'>('all');
  const [q, setQ] = useState('');
  const [openId, setOpenId] = useState<string | null>(null);

  const norm = (s: string) => s.toLowerCase().replace(/[\u064B-\u0652]/g, '');

  const list = useMemo(() => {
    const nq = norm(q.trim());
    return WF_AGENTS.filter((a) => {
      if (dept !== 'all' && a.dept !== dept) return false;
      if (!nq) return true;
      return norm(`${a.id} ${a.name} ${a.title} ${a.mission} ${a.reportsTo}`).includes(nq);
    });
  }, [dept, q]);

  const grouped = useMemo(() => {
    return WF_DEPTS.map((d) => ({ dept: d, rows: list.filter((a) => a.dept === d.id) })).filter((g) => g.rows.length > 0);
  }, [list]);

  const specPending = WF_DRIFT.missing;

  return (
    <div className="hq-view">
      <section className="hq-card2 hq-wf-intro" aria-label="سجل الوكلاء">
        <div className="hq-stage-head">
          <h2 className="hq-h2">سجل الوكلاء — من وثيقة <L>AWS-001</L></h2>
          <span className="hq-stage-hint">{WF_AGENTS.length} مواصفة وكيل · {WF_DRIFT.master.total} دور في الـMaster</span>
        </div>
        <p className="hq-hint">
          التاب ده بيوصف كل وكيل زي ما وثيقة مواصفات القوى العاملة بتقول: مهمته، مسؤولياته، مدخلاته ومخرجاته، أدواته،
          صلاحية قراره، الممنوع عليه، وقواعد تصعيده. الوثيقة بتوصّف <b>{WF_AGENTS.length}</b> وكيل، والـMaster فيه{' '}
          <b>{WF_DRIFT.master.total}</b> دور — الفرق معروض تحت بالاسم، مش متسوّى في السكات.
        </p>
        <p className="hq-wf-warn">
          عرض فقط: الصلاحيات والممنوعات هنا <b>وصف مكتوب</b>، مش تنفيذ. الصفحة مش بتقدر تمنع وكيل من حاجة — المنع الحقيقي لازم
          يبقى في طبقة الأدوات نفسها (tool permissions) في الـbackend.
        </p>
      </section>

      <section className="hq-card2" aria-label="قواعد التنفيذ التلاتة">
        <div className="hq-stage-head">
          <h2 className="hq-h2">قواعد التنفيذ التلاتة</h2>
          <span className="hq-stage-hint">مطلوبة كقواعد تصميم، مش شعارات</span>
        </div>
        <ol className="hq-wf-rules">
          {WF_RULES.map((r) => (
            <li key={r.n}>
              <span className="hq-wf-rule-n">{r.n}</span>
              <h3>{r.ar}</h3>
              <p>{r.body}</p>
              <span className="hq-wf-src">{r.src}</span>
            </li>
          ))}
        </ol>
      </section>

      <section className="hq-card2" aria-label="الفرق بين الوثيقتين">
        <div className="hq-stage-head">
          <h2 className="hq-h2">الفرق في الترقيم بين الـMaster ووثيقة الوكلاء</h2>
          <span className="hq-stage-hint">مش متسوّى — معروض</span>
        </div>

        <div className="hq-wf-tablewrap">
          <table className="hq-wf-table">
            <thead>
              <tr>
                <th>القسم</th>
                <th>الـMaster</th>
                <th>وثيقة الوكلاء</th>
                <th>الفرق</th>
              </tr>
            </thead>
            <tbody>
              {WF_DEPTS.map((d) => {
                const m = WF_DRIFT.master.byDept[d.id];
                const s = WF_DRIFT.spec.byDept[d.id];
                const diff = s - m;
                return (
                  <tr key={d.id} data-diff={diff === 0 ? '0' : diff > 0 ? 'up' : 'down'}>
                    <td>
                      {d.ar} <L>{d.id}</L>
                    </td>
                    <td>{m}</td>
                    <td>{s}</td>
                    <td>{diff === 0 ? '—' : diff > 0 ? `أكثر ${diff}` : `أقل ${Math.abs(diff)}`}</td>
                  </tr>
                );
              })}
              <tr data-diff="down">
                <td>
                  <b>الإجمالي</b>
                </td>
                <td>
                  <b>{WF_DRIFT.master.total}</b>
                </td>
                <td>
                  <b>{WF_DRIFT.spec.total}</b>
                </td>
                <td>
                  <b>أقل {Math.abs(WF_DRIFT.spec.total - WF_DRIFT.master.total)}</b>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <div className="hq-wf-drift-notes">
          <div>
            <h3>أدوار في الـMaster ومالهاش مواصفة هنا</h3>
            <ul>
              {specPending.map((m) => (
                <li key={m.id}>
                  <span className="hq-wf-pend">{m.id}</span> <L>{m.name}</L> <span className="hq-wf-dim">({m.ar})</span> — مصمّم،
                  ولسه بدون مواصفة
                </li>
              ))}
            </ul>
          </div>
          <div>
            <h3>دور زايد في وثيقة الوكلاء</h3>
            <ul>
              {WF_DRIFT.added.map((m) => (
                <li key={m.id}>
                  <span className="hq-wf-new">{m.id}</span> <L>{m.name}</L> <span className="hq-wf-dim">({m.ar})</span> — مضاف في
                  الإصدار ده، مش موجود في الـ<L>Master</L>
                </li>
              ))}
            </ul>
          </div>
          <div>
            <h3>أدوار اتبدلت أرقامها</h3>
            <ul>
              {WF_DRIFT.swapped.map((m) => (
                <li key={m.id}>
                  <span className="hq-wf-swap">{m.id}</span> الـ<L>Master</L>: <L>{m.master}</L> · الوثيقة: <L>{m.spec}</L>
                </li>
              ))}
            </ul>
          </div>
          <div>
            <h3>أدوار اتغيّر اسمها</h3>
            <ul>
              {WF_DRIFT.renamed.map((m) => (
                <li key={m.id}>
                  <span className="hq-wf-swap">{m.id}</span> الـ<L>Master</L>: <L>{m.master}</L> · الوثيقة: <L>{m.spec}</L>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      <section className="hq-card2" aria-label="هوية الوكيل مقابل النسخة">
        <div className="hq-stage-head">
          <h2 className="hq-h2">هوية الوكيل مش هوية الموديل</h2>
          <span className="hq-stage-hint">6 نسخ شغالة بتغطي 20 دور</span>
        </div>
        <p className="hq-hint">
          الوكيل (النسخة) هو اللي بيشتغل فعليًا، والدور هو المسمى. النسخة الواحدة بتغطي أكتر من دور، وكل دور بيحتفظ
          بصلاحياته وسجل أدائه وهويته لوحده. نفس الموديل ممكن يشغّل كل الأدوار دي — ومع ذلك كل دور بيتحاسب لوحده.
        </p>

        <div className="hq-wf-instances">
          {AGENTS.map((ag) => {
            const missingSpec = ag.roles.filter((r) => !specById(r));
            return (
              <div className="hq-wf-inst" key={ag.id}>
                <div className="hq-wf-inst-head">
                  <span className="hq-wf-id">{ag.id}</span>
                  <span className="hq-wf-inst-name">{ag.ar}</span>
                  <span className="hq-wf-inst-state">{ag.status}</span>
                </div>
                <div className="hq-wf-chips">
                  {ag.roles.map((r) => (
                    <span className="hq-wf-chip" key={r} data-nospec={missingSpec.includes(r) ? '1' : undefined} title={roleEn(r)}>
                      {r}
                    </span>
                  ))}
                </div>
                <p className="hq-wf-inst-note">
                  {ag.roles.length} دور · {ag.success}% نجاح · ${ag.cost.toFixed(2)}/يوم
                  {missingSpec.length > 0 && (
                    <>
                      {' '}
                      · <span className="hq-wf-dim">{missingSpec.join('، ')} بدون مواصفة في <L>AWS-001</L></span>
                    </>
                  )}
                </p>
              </div>
            );
          })}
        </div>

        <div className="hq-wf-split">
          <div>
            <h3>مثال الوثيقة (1.4): دور واحد، نسختين</h3>
            <p>
              <L>FO-20</L> دور منطقي واحد (مطابقة البنك). عميل <L>A</L> وعميل <L>B</L> بيهم نسختين منفصلتين: نفس الموديل
              ونفس التعليمات، لكن سياق عميل مختلف، بيانات اعتماد مختلفة، سجلات مهام منفصلة، وصلاحيات بيانات مشتركة مش
              موجودة.
            </p>
          </div>
          <div>
            <h3>إمتى يتعمل وكيل جديد؟ (1.4)</h3>
            <ul className="hq-wf-crit">
              {WF_SEPARATION.map((s) => (
                <li key={s}>{s}</li>
              ))}
            </ul>
          </div>
        </div>

        <div className="hq-wf-attrs">
          <h3>معيار هوية الوكيل (1.3) — 12 خاصية لكل وكيل</h3>
          <div className="hq-wf-chips">
            {WF_IDENTITY_ATTRS.map((x) => (
              <span className="hq-wf-chip" key={x}>
                {x}
              </span>
            ))}
          </div>
        </div>
      </section>

      <section className="hq-card2" aria-label="سجل المواصفات">
        <div className="hq-stage-head">
          <h2 className="hq-h2">المواصفات — {WF_AGENTS.length} وكيل</h2>
          <span className="hq-stage-hint">اضغط على أي وكيل يفتح مواصفته كاملة</span>
        </div>

        <div className="hq-wf-tools">
          <div className="hq-wf-filters" role="group" aria-label="فلتر القسم">
            <button type="button" data-on={dept === 'all' ? '1' : undefined} onClick={() => setDept('all')}>
              الكل <span className="hq-wf-count">{WF_AGENTS.length}</span>
            </button>
            {WF_DEPTS.map((d) => (
              <button type="button" key={d.id} data-on={dept === d.id ? '1' : undefined} onClick={() => setDept(d.id)}>
                {d.ar} <span className="hq-wf-count">{d.count}</span>
              </button>
            ))}
          </div>
          <input
            className="hq-wf-search"
            type="search"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="دوّر باسم الوكيل أو رقمه أو مهمته…"
            aria-label="بحث في الوكلاء"
          />
        </div>

        {list.length === 0 && <p className="hq-wf-empty">مفيش وكيل مطابق للبحث.</p>}

        {grouped.map((g) => (
          <div className="hq-wf-group" key={g.dept.id}>
            <h3 className="hq-wf-group-head">
              {g.dept.ar} <L>{g.dept.id}</L> <span className="hq-wf-dim">— {g.rows.length}</span>
            </h3>
            <ul className="hq-wf-list">
              {g.rows.map((a) => (
                <AgentRow key={a.id} a={a} open={openId === a.id} onToggle={() => setOpenId(openId === a.id ? null : a.id)} />
              ))}
            </ul>
          </div>
        ))}

        <p className="hq-legend-note">
          كل الحقول منقولة من نص وثيقة <L>AWS-001 v1.0</L>. الحقول اللي الوثيقة ما ذكرتهاش مكتوب عليها «غير مذكور في
          الوثيقة» بدل ما تتخمّن. المسمى الوظيفي اللي الوثيقة ما كتبتهوش صريح اتاخد من اسم الدور نفسه.
        </p>
      </section>
    </div>
  );
}
