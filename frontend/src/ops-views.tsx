import React from 'react';
import {
  WORKFLOWS, STAGES, WF_STATES, TASK_RECORD, POSTING_STATES, GATES, DELIVERY_STATUSES, DELIVERY_STATUSES_AR,
  REVIEW_TRIGGERS, FPU_EXAMPLES, COMPLEXITY, PHASES, CLIENT_CONFIGS, PRINCIPLES,
  type Wf,
} from './ops';
import { TIERS, CLIENTS } from './commercial';

const L = ({ children }: { children: React.ReactNode }) => <span dir="ltr" className="hq-ltr">{children}</span>;

const stateAr = (en: string) => WF_STATES.find((x) => x.en === en)?.ar ?? en;

const PhaseBadge = ({ p }: { p: number }) => (
  <span className="hq-ops-phase" data-p={p}>المرحلة {p}</span>
);

function StageChain({ run }: { run: NonNullable<Wf['run']> }) {
  return (
    <ol className="hq-ops-stages" aria-label="مراحل دورة العمل">
      {STAGES.map((s, i) => {
        const st = i < run.stage ? 'done' : i === run.stage ? 'current' : 'next';
        return (
          <li key={s.en} data-state={st} title={s.en}>
            <span className="hq-ops-dot" aria-hidden="true">{st === 'done' ? '✓' : i + 1}</span>
            <span className="hq-ops-st-name">{s.ar}</span>
          </li>
        );
      })}
    </ol>
  );
}

export function OpsView() {
  const active = WORKFLOWS.filter((w) => w.run);
  const planned = WORKFLOWS.filter((w) => !w.run);
  const sample = WORKFLOWS.find((w) => w.id === 'WF-01')!;
  const clientName = (id: string) => CLIENTS.find((c) => c.id === id)?.name ?? id;

  return (
    <div className="hq-view">
      <section className="hq-card2" aria-label="مبادئ التشغيل">
        <div className="hq-struct-head">
          <h2 className="hq-h2">العمليات — من وثيقة SDB-001</h2>
          <span className="hq-ops-tag">عرض فقط · مش محرّك تنفيذ</span>
        </div>
        <p className="hq-hint">
          التاب ده بيوصف إزاي الخدمة بتتعمل وتتسلّم: الـ10 workflows، مراحلها، حالاتها، سجل المهمة القياسي، عدّ المعاملات، بوابات الاعتماد، والإعداد المحاسبي لكل عميل. مفيش هنا أي تنفيذ فعلي — مفيش ترحيل ولا اعتماد ولا استدعاء لأنظمة العملاء.
        </p>
        <ul className="hq-ops-principles">
          {PRINCIPLES.map((p) => (
            <li key={p.n}>
              <span className="hq-ops-pn">{p.n}</span>
              <b>{p.ar}</b>
              <span>{p.desc}</span>
            </li>
          ))}
        </ul>
      </section>

      <section className="hq-card2" aria-label="مراحل الإطلاق">
        <h2 className="hq-h2">مراحل الإطلاق (القسم 19)</h2>
        <ul className="hq-ops-phases">
          {PHASES.map((p) => (
            <li key={p.n} data-on={p.n === 1 ? 'true' : undefined}>
              <span className="hq-ops-ph">المرحلة {p.n}</span>
              <b>{p.ar}</b>
              <span className="hq-ops-phitems">{p.items.join(' · ')}</span>
            </li>
          ))}
        </ul>
      </section>

      <section className="hq-card2" aria-label="دورات العمل">
        <h2 className="hq-h2">دورات العمل العشر (WF-00 إلى WF-09)</h2>
        <p className="hq-hint">{active.length} مفعّلة في المرحلة 1، و{planned.length} مخططة للمرحلتين 2 و3. كل دورة ليها owner ووكلاء تنفيذ ومراجعة مستقلة.</p>
        <ul className="hq-ops-wfs">
          {WORKFLOWS.map((w) => (
            <li key={w.id} className="hq-ops-wf" data-on={w.run ? 'true' : undefined}>
              <div className="hq-ops-wfhead">
                <span className="hq-ops-wfid"><L>{w.id}</L></span>
                <div className="hq-ops-wfname">
                  <b>{w.ar}</b>
                  <span className="hq-cell-sub"><L>{w.en}</L> · {w.service}</span>
                </div>
                <PhaseBadge p={w.phase} />
                {w.run
                  ? <span className="hq-ops-chip" data-k="on">نشط في المرحلة 1 · {stateAr(w.run.state)}</span>
                  : <span className="hq-ops-chip" data-k="plan">مخطط</span>}
              </div>
              <p className="hq-ops-obj">{w.objective}</p>
              <div className="hq-ops-meta">
                <span><b>Owner</b> <L>{w.owner}</L></span>
                {w.supervisor && <span><b>مشرف</b> <L>{w.supervisor}</L></span>}
                <span><b>تنفيذ</b> <L>{w.exec.join(' · ')}</L></span>
                <span><b>مراجعة</b> <L>{w.review.join(' · ')}</L></span>
              </div>
              {w.run ? (
                <div className="hq-ops-run">
                  <div className="hq-ops-runhead">
                    <span>الحالة الحالية عند: <b>{clientName(w.run.client)}</b> <L>{w.run.task}</L></span>
                    {w.run.note && <span className="hq-cell-sub">{w.run.note}</span>}
                  </div>
                  <StageChain run={w.run} />
                </div>
              ) : (
                <p className="hq-ops-note">مفيش نسخة شغالة: الدورة دي لسه مش مفعّلة، ومحتاجة اختبار وقبول قبل التشغيل على بيانات عميل.</p>
              )}
            </li>
          ))}
        </ul>
      </section>

      <section className="hq-card2" aria-label="سجل المهمة القياسي">
        <h2 className="hq-h2">سجل المهمة القياسي (القسم 1.4) — نسخة شغالة على {sample.id}</h2>
        <p className="hq-hint">كل عملية لازم يكون لها سجل مهمة واحد بالحقول الـ18 دي. اللي تحت مثال من WF-01 على {clientName('CL-01')}.</p>
        <div className="hq-ops-record">
          <div className="hq-scroll">
            <table className="hq-table hq-ops-table">
              <tbody>
                {TASK_RECORD.map((f) => (
                  <tr key={f.en}>
                    <th><span>{f.ar}</span><span className="hq-cell-sub"><L>{f.en}</L></span></th>
                    <td>{f.value}{f.note && <span className="hq-cell-sub hq-cell-note">{f.note}</span>}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="hq-ops-split">
            <h3 className="hq-ops-h3">المعالجة مقابل الاعتماد (Stage F)</h3>
            <ul className="hq-ops-posting">
              {POSTING_STATES.map((s) => (
                <li key={s.en} data-done={s.done ? 'true' : undefined}>
                  <span className="hq-ops-pdot" aria-hidden="true">{s.done ? '✓' : '·'}</span>
                  <span className="hq-ops-pname">{s.ar}<span className="hq-cell-sub"><L>{s.en}</L></span></span>
                  <span className="hq-ops-pby"><L>{s.by}</L></span>
                </li>
              ))}
            </ul>
            <div className="hq-ops-rules">
              <p><b>الترحيل ما بيحصلش غير بعد اعتماد العميل.</b> الوثيقة بتقول إن الترحيل ما ينفعش يحصل إلا من خلال عملية مصرّح بها من العميل (<L>Posting may occur only through a client-authorized process</L>)، والوكيل ما ينفعش يدّعي إن القيد اترحّل إلا لما نظام العميل يأكد.</p>
              <p><b>اللي أعدّ ما ينفعش يكون هو المعتمد.</b> المراجعة المستقلة من Risk &amp; Quality، والاعتماد من ممثل العميل المعتمد — مش من الوكيل اللي عمل الشغل.</p>
              <p>الحالات الخمس منفصلة عن بعضها وكل واحدة ليها معنى مستقل: مُعدّ، بعدها مُراجَع، بعدها معتمد، بعدها مُرحَّل، وفي أي نقطة ممكن يبقى مرفوض. الشغل في المثال ده واقف عند «معتمد» — لسه مش مُرحَّل.</p>
            </div>
          </div>
        </div>
      </section>

      <section className="hq-card2" aria-label="حالات دورة العمل">
        <h2 className="hq-h2">حالات دورة العمل (12 حالة، القسم 1.3)</h2>
        <p className="hq-hint">
          دي مفردات حالة <b>تشغيل الـworkflow</b>، ومختلفة عن حالات تاب المهام (14 حالة من Part 12.2 في الـMaster Blueprint). فيه تشابه في الاسم بس (قيد التنفيذ / قيد المراجعة)، والمعنى مختلف: حالة المهمة بتوصف شغل وكيل، وحالة الدورة بتوصف موقع النسخة في المسار.
        </p>
        <ul className="hq-ops-states">
          {WF_STATES.map((s) => (
            <li key={s.en} data-used={s.en === 'Awaiting Approval' || s.en === 'Under Review' || s.en === 'In Progress' || s.en === 'Delivered' ? 'true' : undefined}>
              <b>{s.ar}</b>
              <span className="hq-cell-sub"><L>{s.en}</L></span>
            </li>
          ))}
        </ul>
        <p className="hq-hint">الحالات الملوّنة هي اللي فيها نسخ شغالة في العينة فوق.</p>
      </section>

      <section className="hq-card2" aria-label="بوابات الاعتماد">
        <h2 className="hq-h2">بوابات المراجعة والإفراج (القسم 14)</h2>
        <div className="hq-ops-gates">
          <div>
            <h3 className="hq-ops-h3">البوابات الست الإلزامية</h3>
            <ol className="hq-ops-gatelist">
              {GATES.map((g) => (
                <li key={g.n}>
                  <span className="hq-ops-gn">{g.n}</span>
                  <span><b>{g.ar}</b><span className="hq-cell-sub"><L>{g.en}</L></span></span>
                  <span className="hq-ops-gdesc">{g.desc}</span>
                </li>
              ))}
            </ol>
          </div>
          <div>
            <h3 className="hq-ops-h3">حالات التسليم</h3>
            <ul className="hq-ops-delivery">
              {DELIVERY_STATUSES.map((d, i) => (
                <li key={d}><b>{DELIVERY_STATUSES_AR[i]}</b><span className="hq-cell-sub"><L>{d}</L></span></li>
              ))}
            </ul>
            <h3 className="hq-ops-h3">بنود محتاجة مراجعة معزّزة</h3>
            <ul className="hq-ops-review">
              {REVIEW_TRIGGERS.map((r) => (
                <li key={r}>{r}</li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      <section className="hq-card2" aria-label="عدّ المعاملات">
        <h2 className="hq-h2">عدّ المعاملات وحدود الباقات (القسم 16)</h2>
        <div className="hq-ops-count">
          <div className="hq-ops-unit">
            <h3 className="hq-ops-h3">Financial Processing Unit (FPU)</h3>
            <p>حدث محاسبي واحد بيحتاج معالجة. فاتورة المصدر والقيد الناتج عنها ما بيتعدّوش معاملتين لو بيمثّلوا نفس الحدث.</p>
            <ul>{FPU_EXAMPLES.map((e) => <li key={e}>{e}</li>)}</ul>
          </div>
          <div className="hq-ops-unit">
            <h3 className="hq-ops-h3">Bank Activity Unit (BAU)</h3>
            <p>سطر كشف بنكي واحد بيحتاج مطابقة أو تحقيق. السطور الروتينية ممكن تبقى جوه حدود الباقة، والبنود المعقّدة أو غير المحددة أو اللي بتحتاج تحقيق يدوي ممكن تتسعّر لوحدها حسب العقد.</p>
            <div className="hq-scroll">
              <table className="hq-table hq-ops-limits">
                <thead><tr><th>الباقة</th><th>حد الوحدات الشهرية</th><th>الحسابات البنكية</th><th>الكيانات</th></tr></thead>
                <tbody>
                  {TIERS.eg.map((t) => (
                    <tr key={t.id}>
                      <td><L>{t.en}</L></td>
                      <td><L>{t.tx}</L></td>
                      <td><L>{t.banks}</L></td>
                      <td><L>{t.entities}</L></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="hq-hint">نفس الأرقام (100 / 300 / 800) في تاب الباقات للسوقين. الوثيقة بتقول إنها افتراضات تجارية أولية ولازم تتحقق بقياس حمل شغل حقيقي في الـpilot.</p>
          </div>
        </div>
        <h3 className="hq-ops-h3">عوامل التعقيد اللي ممكن تبرّر رسوم إضافية</h3>
        <ul className="hq-ops-complex">{COMPLEXITY.map((c) => <li key={c}>{c}</li>)}</ul>
        <p className="hq-hint">النطاق التجاري الفعلي لازم يتوثق في اتفاقية التعاقد مع العميل.</p>
      </section>

      <section className="hq-card2" aria-label="الإعداد المحاسبي لكل عميل">
        <h2 className="hq-h2">الإعداد المحاسبي لكل عميل</h2>
        <p className="hq-warn">
          العزل بين العملاء مش مفروض من الصفحة دي. الصفحة بتعرض إعدادات نموذجية بس؛ العزل الحقيقي (دليل حسابات منفصل، سياسات منفصلة، منع أي بيانات عميل من سياق عميل تاني) لازم يفرضه backend بصلاحيات وسجل تتبع — وده مش موجود في المشروع الحالي.
        </p>
        <ul className="hq-ops-clients">
          {CLIENT_CONFIGS.map((c) => (
            <li key={c.id}>
              <div className="hq-ops-cchead">
                <b>{clientName(c.id)}</b>
                <span className="hq-ops-chip" data-k={c.status === 'جاهز' ? 'on' : 'plan'}>{c.status}</span>
              </div>
              <dl className="hq-ops-cc">
                <div><dt>الدليل</dt><dd>{c.coa}</dd></div>
                <div><dt>عدد الحسابات</dt><dd><L>{c.coaAccounts}</L></dd></div>
                <div><dt>الإطار</dt><dd><L>{c.framework}</L></dd></div>
                <div><dt>العملة</dt><dd><L>{c.currency}</L></dd></div>
                <div><dt>الفترة</dt><dd>{c.period}</dd></div>
                <div><dt>السياسات</dt><dd>{c.policies.join(' · ')}</dd></div>
              </dl>
            </li>
          ))}
        </ul>
        <p className="hq-hint">القيم دي أمثلة على شكل الـClient Accounting Profile في WF-00 (دليل الحسابات، السياسات، العملة، الفترة، الإطار) — مش إعدادات عملاء حقيقيين.</p>
      </section>
    </div>
  );
}
