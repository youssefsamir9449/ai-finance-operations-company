import React, { useMemo, useState } from 'react';
import {
  MARKETS, TIERS, TIER_ORDER, CONTRACT_POLICY, ADDONS, EXTRA_UNITS, calcEstimate, fm, pct,
  SECTORS, CLIENTS, CLOSING, CLOSING_TODAY, DOC_PORTFOLIO, KPI_SPEC,
  type MarketId, type TierId, type Client,
} from './commercial';

const L = ({ children }: { children: React.ReactNode }) => <span dir="ltr" className="hq-ltr">{children}</span>;
const num = (s: string) => {
  const n = Number(s.replace(/,/g, '').trim());
  return s.trim() !== '' && Number.isFinite(n) && n >= 0 ? n : 0;
};
const RangeText = ({ cur, r }: { cur: 'EGP' | 'USD'; r: [number, number] }) => (
  <L>
    {fm(cur, r[0])} – {cur === 'EGP' ? Math.round(r[1]).toLocaleString('en-US') : fm(cur, r[1])}
  </L>
);

export function PolicyBar() {
  return (
    <section className="hq-policy" aria-label="سياسة التعاقد">
      <h3 className="hq-policy-h">سياسة التعاقد (وثيقة MVP، القسم 5.5)</h3>
      <ul>
        {CONTRACT_POLICY.map((p) => (
          <li key={p}>{p}</li>
        ))}
      </ul>
    </section>
  );
}

/* ---------------- الباقات + الحاسبة ---------------- */

export function PackagesView() {
  const [market, setMarket] = useState<MarketId>('eg');
  const [tierId, setTierId] = useState<TierId>('growth');
  const [blocks, setBlocks] = useState(0);
  const [banks, setBanks] = useState(0);
  const [ents, setEnts] = useState(0);
  const [addons, setAddons] = useState<string[]>([]);
  const [uBlock, setUBlock] = useState('');
  const [uBank, setUBank] = useState('');
  const [uEnt, setUEnt] = useState('');
  const [xCost, setXCost] = useState('');
  const [agreed, setAgreed] = useState('');
  const [expCost, setExpCost] = useState('');

  const mk = MARKETS.find((m) => m.id === market)!;
  const tier = TIERS[market].find((t) => t.id === tierId)!;
  const c = useMemo(
    () =>
      calcEstimate(tier, {
        blocks, banks, entities: ents,
        unitBlock: num(uBlock), unitBank: num(uBank), unitEntity: num(uEnt), extraCost: num(xCost),
        price: agreed.trim() ? num(agreed) : null,
        cost: expCost.trim() ? num(expCost) : null,
      }),
    [tier, blocks, banks, ents, uBlock, uBank, uEnt, xCost, agreed, expCost],
  );
  const unpriced = (blocks > 0 && !num(uBlock)) || (banks > 0 && !num(uBank)) || (ents > 0 && !num(uEnt));
  const toggleAddon = (id: string) => setAddons((p) => (p.includes(id) ? p.filter((x) => x !== id) : [...p, id]));
  const outOfRange = agreed.trim() && (num(agreed) < c.priceLo || num(agreed) > c.priceHi);
  const step = (set: (n: number) => void, v: number, d: number) => set(Math.max(0, Math.min(20, v + d)));

  return (
    <div className="hq-view">
      <section className="hq-card2" aria-label="الباقات">
        <div className="hq-struct-head">
          <h2 className="hq-h2">الباقات والأسعار</h2>
          <div className="hq-seg" role="group" aria-label="السوق">
            {MARKETS.map((m) => (
              <button key={m.id} type="button" className="hq-seg-b" data-on={market === m.id ? 'true' : undefined} onClick={() => setMarket(m.id)}>
                {m.ar} ({m.cur})
              </button>
            ))}
          </div>
        </div>
        <p className="hq-hint">{mk.marketNote} الأسعار نطاقات من الوثيقة، مش أسعار نهائية.</p>
        <div className="hq-tiers">
          {TIERS[market].map((t) => (
            <article key={t.id} className="hq-tier" data-reco={t.recommended ? 'true' : undefined} data-sel={t.id === tierId ? 'true' : undefined}>
              <header>
                <h3>
                  {t.en} <span className="hq-tier-ar">{t.ar}</span>
                </h3>
                {t.recommended && <span className="hq-reco">موصى بها</span>}
              </header>
              <p className="hq-tier-price">
                <RangeText cur={mk.cur} r={t.price} />
              </p>
              <p className="hq-tier-sub">{mk.taxNote} · {t.audience}</p>
              <ul className="hq-limits">
                <li><b>{t.tx}</b> معاملة شهريًا</li>
                <li><b>{t.entities}</b> كيان قانوني</li>
                <li><b>{t.banks}</b> {t.banks === 1 ? 'حساب بنكي' : 'حسابات بنكية'}</li>
              </ul>
              <ul className="hq-svc">
                {t.services.map((s) => (
                  <li key={s.name} data-low={s.from !== t.id ? 'true' : undefined}>
                    {s.name}
                  </li>
                ))}
              </ul>
              <p className="hq-tier-cost">
                تكلفة تشغيل متغيرة متوقعة (فرضية الوثيقة): <RangeText cur={mk.cur} r={t.cost} />
              </p>
              <button type="button" className="hq-btn hq-btn-ok" onClick={() => setTierId(t.id)}>
                {t.id === tierId ? 'محددة في الحاسبة' : 'احسب هذه الباقة'}
              </button>
            </article>
          ))}
        </div>
        <p className="hq-hint">الخدمات المعتمة جاية من الباقة اللي تحتها (تراكمي). حدود المعاملات مبدئية وبتتعرّف في العقد، وتجاوزها بيتسعّر لوحده.</p>
        <PolicyBar />
      </section>

      <section className="hq-card2 hq-calc" aria-label="حاسبة التسعير">
        <h2 className="hq-h2">حاسبة التسعير (تقدير تخطيطي)</h2>
        <p className="hq-warn hq-calc-warn">
          ده تقدير للتخطيط مش عرض سعر. الوثيقة بتدّي نطاقات للاشتراك والتكلفة، لكن ما حدّدتش سعر الزيادات ولا الإضافات. أي رقم تكتبه للزيادات هو فرضية منك.
        </p>
        <div className="hq-calc-grid">
          <div className="hq-calc-in">
            <div className="hq-field">
              <span className="hq-lbl">السوق</span>
              <div className="hq-seg">
                {MARKETS.map((m) => (
                  <button key={m.id} type="button" className="hq-seg-b" data-on={market === m.id ? 'true' : undefined} onClick={() => setMarket(m.id)}>
                    {m.ar}
                  </button>
                ))}
              </div>
            </div>
            <div className="hq-field">
              <span className="hq-lbl">الباقة</span>
              <div className="hq-seg">
                {TIER_ORDER.map((id) => (
                  <button key={id} type="button" className="hq-seg-b" data-on={tierId === id ? 'true' : undefined} onClick={() => setTierId(id)}>
                    {TIERS[market].find((t) => t.id === id)!.en}
                  </button>
                ))}
              </div>
            </div>

            {[
              { k: 'block', v: blocks, set: setBlocks, u: uBlock, setU: setUBlock },
              { k: 'bank', v: banks, set: setBanks, u: uBank, setU: setUBank },
              { k: 'entity', v: ents, set: setEnts, u: uEnt, setU: setUEnt },
            ].map((row) => {
              const spec = EXTRA_UNITS.find((e) => e.id === row.k)!;
              return (
                <div className="hq-field hq-field-row" key={row.k}>
                  <div className="hq-field-main">
                    <span className="hq-lbl">{spec.ar} <span className="hq-lbl-basis">({spec.basis})</span></span>
                    <div className="hq-stepper">
                      <button type="button" aria-label={`قلّل ${spec.ar}`} onClick={() => step(row.set, row.v, -1)}>−</button>
                      <b>{row.v}</b>
                      <button type="button" aria-label={`زوّد ${spec.ar}`} onClick={() => step(row.set, row.v, 1)}>+</button>
                    </div>
                  </div>
                  <label className="hq-unit-in">
                    <span className="hq-lbl">سعر الوحدة (فرضية منك)</span>
                    <input type="text" inputMode="decimal" dir="ltr" value={row.u} onChange={(e) => row.setU(e.target.value)} placeholder="مش في الوثيقة" aria-label={`سعر ${spec.ar}`} />
                  </label>
                </div>
              );
            })}
            <label className="hq-field">
              <span className="hq-lbl">تكلفة مباشرة إضافية شهريًا للزيادات (فرضية منك)</span>
              <input className="hq-in" type="text" inputMode="decimal" dir="ltr" value={xCost} onChange={(e) => setXCost(e.target.value)} placeholder="0" aria-label="تكلفة إضافية" />
            </label>

            <div className="hq-field">
              <span className="hq-lbl">إضافات (الوثيقة بتحدد طريقة التسعير بس، مش المبلغ)</span>
              <ul className="hq-addons">
                {ADDONS.map((a) => (
                  <li key={a.id}>
                    <label>
                      <input type="checkbox" checked={addons.includes(a.id)} onChange={() => toggleAddon(a.id)} />
                      <span>
                        <b>{a.ar}</b> <span className="hq-lbl-basis">{a.en} · {a.basis}</span>
                      </span>
                    </label>
                  </li>
                ))}
              </ul>
            </div>

            <div className="hq-field hq-field-2">
              <label>
                <span className="hq-lbl">سعر متفق عليه (اختياري)</span>
                <input className="hq-in" type="text" inputMode="decimal" dir="ltr" value={agreed} onChange={(e) => setAgreed(e.target.value)} placeholder={`ضمن ${tier.price[0]}-${tier.price[1]}`} aria-label="سعر متفق عليه" />
              </label>
              <label>
                <span className="hq-lbl">تكلفة متوقعة (اختياري)</span>
                <input className="hq-in" type="text" inputMode="decimal" dir="ltr" value={expCost} onChange={(e) => setExpCost(e.target.value)} placeholder={`ضمن ${tier.cost[0]}-${tier.cost[1]}`} aria-label="تكلفة متوقعة" />
              </label>
            </div>
          </div>

          <div className="hq-calc-out" aria-live="polite">
            <h3 className="hq-calc-h">{mk.ar} · {tier.en}</h3>
            <dl className="hq-dl">
              <div><dt>السعر الشهري</dt><dd data-k="price"><RangeText cur={mk.cur} r={[c.priceLo, c.priceHi]} /></dd></div>
              <div><dt>التكلفة المباشرة المتوقعة</dt><dd data-k="cost"><RangeText cur={mk.cur} r={[c.costLo, c.costHi]} /></dd></div>
              <div><dt>ربح إجمالي شهري</dt><dd data-k="gp"><RangeText cur={mk.cur} r={[c.gpLo, c.gpHi]} /></dd></div>
              <div><dt>هامش الربح الإجمالي</dt><dd data-k="gm"><L>{pct(c.gmWorst)} – {pct(c.gmBest)}</L></dd></div>
              <div><dt>عند منتصف النطاقين</dt><dd data-k="gmmid"><L>{pct(c.gmMid)}</L></dd></div>
              {c.exactGm !== null && (
                <div className="hq-exact"><dt>بسعرك وتكلفتك</dt><dd data-k="exact"><L>{fm(mk.cur, c.exactGp!)} · {pct(c.exactGm)}</L></dd></div>
              )}
              <div><dt>حدود الاستخدام</dt><dd data-k="limits"><L>{c.txLimit} tx · {c.bankLimit} bank · {c.entityLimit} entity</L></dd></div>
              <div><dt>أقل قيمة تعاقد (3 شهور)</dt><dd data-k="min"><RangeText cur={mk.cur} r={[c.minContractLo, c.minContractHi]} /></dd></div>
              {addons.includes('onboarding') && (
                <div><dt>رسوم التأسيس (مرة واحدة)</dt><dd data-k="onb"><RangeText cur={mk.cur} r={mk.onboarding} /></dd></div>
              )}
            </dl>
            <p className="hq-hint">الهامش = (السعر − التكلفة) ÷ السعر. الحد الأدنى بيجمع أقل سعر مع أعلى تكلفة، والحد الأقصى العكس.</p>
            {unpriced && <p className="hq-warn">اخترت زيادات من غير سعر للوحدة، فمش محسوبة في السعر. الوثيقة ما حدّدتش سعرها.</p>}
            {outOfRange && <p className="hq-warn">السعر اللي كتبته خارج نطاق الباقة في الوثيقة ({fm(mk.cur, c.priceLo)} – {fm(mk.cur, c.priceHi)}).</p>}
            {addons.filter((a) => a !== 'onboarding').length > 0 && (
              <div className="hq-addon-note">
                <span className="hq-lbl">إضافات مختارة وغير مسعّرة في الوثيقة (مش داخلة في الأرقام فوق):</span>
                <ul>
                  {ADDONS.filter((a) => addons.includes(a.id) && !a.onboarding).map((a) => (
                    <li key={a.id}>{a.ar} · {a.basis}</li>
                  ))}
                </ul>
              </div>
            )}
            <PolicyBar />
          </div>
        </div>
      </section>
    </div>
  );
}

/* ---------------- العملاء: ربحية + إقفال + قطاعات ---------------- */

type Row = Client & { gp: number; gm: number; cur: 'EGP' | 'USD'; share: number };

export function ClientsView() {
  const [sort, setSort] = useState<'margin' | 'price'>('margin');
  const rows: Row[] = useMemo(() => {
    const totals: Record<string, number> = { EGP: 0, USD: 0 };
    CLIENTS.forEach((cl) => {
      const cur = cl.market === 'eg' ? 'EGP' : 'USD';
      totals[cur] += cl.mrr - cl.cost;
    });
    const list = CLIENTS.map((cl) => {
      const cur: 'EGP' | 'USD' = cl.market === 'eg' ? 'EGP' : 'USD';
      const gp = cl.mrr - cl.cost;
      return { ...cl, gp, gm: gp / cl.mrr, cur, share: gp / totals[cur] };
    });
    return list.sort((a, b) => (sort === 'margin' ? a.gm - b.gm : (b.cur === a.cur ? b.mrr - a.mrr : a.cur === 'EGP' ? -1 : 1)));
  }, [sort]);

  const eg = rows.filter((r) => r.cur === 'EGP');
  const topPrice = [...eg].sort((a, b) => b.mrr - a.mrr)[0];
  const lowerBetter = [...eg].filter((r) => r.mrr < topPrice.mrr && r.gp > topPrice.gp).sort((a, b) => a.mrr - b.mrr)[0];
  const sum = (cur: 'EGP' | 'USD', f: (r: Row) => number) => rows.filter((r) => r.cur === cur).reduce((s, r) => s + f(r), 0);
  const docRev = DOC_PORTFOLIO.rows.reduce((s, r) => s + r.count * r.price, 0);
  const docGp = docRev - DOC_PORTFOLIO.directCost;

  return (
    <div className="hq-view">
      <section className="hq-card2" aria-label="ربحية العملاء">
        <div className="hq-struct-head">
          <h2 className="hq-h2">ربحية العملاء</h2>
          <div className="hq-seg">
            <button type="button" className="hq-seg-b" data-on={sort === 'margin' ? 'true' : undefined} onClick={() => setSort('margin')}>الأقل ربحية أولًا</button>
            <button type="button" className="hq-seg-b" data-on={sort === 'price' ? 'true' : undefined} onClick={() => setSort('price')}>الأعلى سعرًا أولًا</button>
          </div>
        </div>
        {topPrice && lowerBetter && (
          <p className="hq-insight">
            <b>{topPrice.name}</b> بيدفع <L>{fm('EGP', topPrice.mrr)}</L> وربحه الإجمالي <L>{fm('EGP', topPrice.gp)}</L> (<L>{pct(topPrice.gm)}</L>).{' '}
            <b>{lowerBetter.name}</b> بيدفع أقل (<L>{fm('EGP', lowerBetter.mrr)}</L>) وربحه أعلى (<L>{fm('EGP', lowerBetter.gp)}</L>، <L>{pct(lowerBetter.gm)}</L>). ده نفس كلام الوثيقة: المقياس هو مساهمة كل عميل، مش السعر.
          </p>
        )}
        <div className="hq-scroll">
          <table className="hq-table hq-ptable">
            <thead>
              <tr>
                <th>العميل</th><th>السوق / الباقة</th><th>معاملات</th><th>MRR</th><th>تكلفة مباشرة</th><th>ربح إجمالي</th><th>الهامش</th><th>نصيبه من المساهمة</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.id} data-low={r.gm < 0.4 ? 'true' : undefined}>
                  <td>
                    <b>{r.name}</b>
                    <span className="hq-cell-sub">{r.id} · {SECTORS.find((s) => s.id === r.sector)?.ar}</span>
                    {r.note && <span className="hq-cell-sub hq-cell-note">{r.note}</span>}
                    {r.extrasNote && <span className="hq-cell-sub">{r.extrasNote}</span>}
                  </td>
                  <td>{r.market === 'eg' ? 'مصر' : 'دولي'} · {TIERS[r.market].find((t) => t.id === r.tier)?.en}</td>
                  <td><L>{r.tx}</L></td>
                  <td><L>{fm(r.cur, r.mrr)}</L></td>
                  <td><L>{fm(r.cur, r.cost)}</L>{r.costAboveRange && <span className="hq-flag">فوق النطاق</span>}</td>
                  <td><L>{fm(r.cur, r.gp)}</L></td>
                  <td>
                    <span className="hq-gm" data-tone={r.gm < 0.4 ? 'low' : r.gm < 0.55 ? 'mid' : 'ok'}>
                      <span className="hq-gm-bar"><i style={{ width: `${Math.max(2, Math.min(100, r.gm * 100))}%` }} /></span>
                      <L>{pct(r.gm)}</L>
                    </span>
                  </td>
                  <td><L>{pct(r.share)}</L></td>
                </tr>
              ))}
            </tbody>
            <tfoot>
              <tr>
                <td colSpan={3}>إجمالي مصر</td>
                <td><L>{fm('EGP', sum('EGP', (r) => r.mrr))}</L></td>
                <td><L>{fm('EGP', sum('EGP', (r) => r.cost))}</L></td>
                <td><L>{fm('EGP', sum('EGP', (r) => r.gp))}</L></td>
                <td><L>{pct(sum('EGP', (r) => r.gp) / sum('EGP', (r) => r.mrr))}</L></td>
                <td />
              </tr>
              <tr>
                <td colSpan={3}>إجمالي دولي</td>
                <td><L>{fm('USD', sum('USD', (r) => r.mrr))}</L></td>
                <td><L>{fm('USD', sum('USD', (r) => r.cost))}</L></td>
                <td><L>{fm('USD', sum('USD', (r) => r.gp))}</L></td>
                <td><L>{pct(sum('USD', (r) => r.gp) / sum('USD', (r) => r.mrr))}</L></td>
                <td />
              </tr>
            </tfoot>
          </table>
        </div>
        <p className="hq-hint">
          العملاء أمثلة. العملتين مش بتتجمع ولا بتتحول. المساهمة هنا = الربح الإجمالي (إيراد − تكلفة مباشرة) زي ما الوثيقة بتحسبها في القسم 8.3، قبل المصروفات الثابتة. تكلفة CL-03 فوق نطاق الباقة في الوثيقة، وده المقصود من المثال.
        </p>
        <PolicyBar />
      </section>

      <section className="hq-card2" aria-label="مثال محفظة الوثيقة">
        <h2 className="hq-h2">مثال محفظة الوثيقة (10 عملاء في مصر، القسم 8.2)</h2>
        <div className="hq-scroll">
          <table className="hq-table">
            <thead><tr><th>عدد العملاء</th><th>الباقة</th><th>السعر</th><th>إجمالي الإيراد</th></tr></thead>
            <tbody>
              {DOC_PORTFOLIO.rows.map((r) => (
                <tr key={r.tier}><td>{r.count}</td><td>{r.tier}</td><td><L>{fm('EGP', r.price)}</L></td><td><L>{fm('EGP', r.count * r.price)}</L></td></tr>
              ))}
            </tbody>
          </table>
        </div>
        <ul className="hq-wf hq-wf4">
          <li className="hq-wf-cell"><span className="hq-kpi-v"><L>{fm('EGP', docRev)}</L></span><span className="hq-kpi-l">MRR</span></li>
          <li className="hq-wf-cell"><span className="hq-kpi-v"><L>{fm('EGP', DOC_PORTFOLIO.directCost)}</L></span><span className="hq-kpi-l">تكاليف مباشرة</span></li>
          <li className="hq-wf-cell"><span className="hq-kpi-v"><L>{fm('EGP', docGp)}</L></span><span className="hq-kpi-l">ربح إجمالي</span></li>
          <li className="hq-wf-cell"><span className="hq-kpi-v"><L>{pct(docGp / docRev)}</L></span><span className="hq-kpi-l">هامش إجمالي</span></li>
        </ul>
        <p className="hq-hint">
          مصروفات ثابتة مفترضة <L>{fm('EGP', DOC_PORTFOLIO.fixed[0])} – {DOC_PORTFOLIO.fixed[1].toLocaleString('en-US')}</L> شهريًا، فالربح التشغيلي قبل الضرايب ومقابل المالك:{' '}
          <L>{fm('EGP', docGp - DOC_PORTFOLIO.fixed[1])} – {(docGp - DOC_PORTFOLIO.fixed[0]).toLocaleString('en-US')}</L>. نقطة التعادل التقريبية بين 3 و5 عملاء بالمزيج ده. أرقام توضيحية مش نتائج.
        </p>
      </section>

      <section className="hq-card2" aria-label="جدول الإقفال">
        <h2 className="hq-h2">الإقفال الشهري لكل عميل (SLA، القسم 6.3)</h2>
        <p className="hq-hint">
          الأيام دي أيام عمل مستهدفة مش ضمان. في المثال، النقطة الحالية في الإقفال هي يوم العمل {CLOSING_TODAY}. التأخير بسبب مستندات ناقصة أو رد العميل مش بيتحسب على الشركة.
        </p>
        <ul className="hq-closing">
          {rows.map((r) => {
            const expected = CLOSING.filter((m) => m.day <= CLOSING_TODAY).length;
            const late = !r.waitingClient && r.closeDone < expected;
            return (
              <li key={r.id} className="hq-close-row">
                <div className="hq-close-head">
                  <b>{r.name}</b>
                  <span className="hq-cell-sub">{r.id}</span>
                  {r.waitingClient ? <span className="hq-tchip" style={{ color: '#d0a6ff', borderColor: '#d0a6ff55', background: '#d0a6ff14' }}>بانتظار العميل</span>
                    : late ? <span className="hq-tchip" style={{ color: '#ffc46b', borderColor: '#ffc46b55', background: '#ffc46b14' }}>متأخر</span>
                    : <span className="hq-tchip" style={{ color: '#7fe0b0', borderColor: '#7fe0b055', background: '#7fe0b014' }}>في الموعد</span>}
                </div>
                <ol className="hq-steps">
                  {CLOSING.map((m, i) => {
                    const state = i < r.closeDone ? 'done' : i === r.closeDone ? 'current' : 'next';
                    return (
                      <li key={m.day} data-state={state} data-due={m.day <= CLOSING_TODAY ? 'true' : undefined} title={m.en}>
                        <span className="hq-step-dot" aria-hidden="true">{state === 'done' ? '✓' : ''}</span>
                        <span className="hq-step-day">يوم {m.day}</span>
                        <span className="hq-step-name">{m.ar}</span>
                      </li>
                    );
                  })}
                </ol>
              </li>
            );
          })}
        </ul>
      </section>

      <section className="hq-card2" aria-label="القطاعات">
        <h2 className="hq-h2">القطاعات المستهدفة (القسم 2.3)</h2>
        <ul className="hq-sectors">
          {SECTORS.map((s) => (
            <li key={s.id} data-p={s.priority}>
              <span className="hq-sector-p">{s.priority}</span>
              <b>{s.ar}</b>
              <span className="hq-cell-sub">{s.en}</span>
              <span className="hq-sector-why">{s.why}</span>
              <span className="hq-cell-sub">{CLIENTS.filter((c) => c.sector === s.id).length} من عملاء العينة</span>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}

/* ---------------- مؤشرات المؤسس الكاملة (القسم 13) ---------------- */

export function KpiBoard({ pending, exceptions, failRate }: { pending: number; exceptions: number; failRate: number }) {
  const egRows = CLIENTS.filter((c) => c.market === 'eg');
  const inRows = CLIENTS.filter((c) => c.market === 'intl');
  const gm = (rs: Client[]) => rs.reduce((s, r) => s + r.mrr - r.cost, 0) / rs.reduce((s, r) => s + r.mrr, 0);
  const expected = CLOSING.filter((m) => m.day <= CLOSING_TODAY).length;
  const onTime = CLIENTS.filter((c) => c.waitingClient || c.closeDone >= expected).length / CLIENTS.length;
  const cpt = (rs: Client[], cur: 'EGP' | 'USD') => fm(cur, rs.reduce((s, r) => s + r.cost, 0) / rs.reduce((s, r) => s + r.tx, 0));
  const worst = [...CLIENTS].sort((a, b) => (a.mrr - a.cost) / a.mrr - (b.mrr - b.cost) / b.mrr)[0];
  const val: Record<string, { v: React.ReactNode; note: string; tone?: 'ok' | 'warn' | 'na' }> = {
    mrr: { v: <span className="hq-two-l"><span>مصر <L>{fm('EGP', egRows.reduce((s, r) => s + r.mrr, 0))}</L></span><span>دولي <L>{fm('USD', inRows.reduce((s, r) => s + r.mrr, 0))}</L></span></span>, note: 'كل عملة لوحدها، من عملاء العينة' },
    gm: { v: <span className="hq-two-l"><span>مصر <L>{pct(gm(egRows))}</L></span><span>دولي <L>{pct(gm(inRows))}</L></span></span>, note: 'مصر تحت الهدف بسبب CL-03', tone: 'warn' },
    cac: { v: 'غير مقاس', note: 'محتاج مصاريف تسويق وعملاء فعليين، مفيش رقم في الوثيقة', tone: 'na' },
    retention: { v: 'غير مقاس', note: 'الهدف سنوي، ولسه مفيش سنة تشغيل', tone: 'na' },
    ontime: { v: <L>{pct(onTime)}</L>, note: 'من جدول الإقفال في العينة', tone: onTime >= 0.95 ? 'ok' : 'warn' },
    rework: { v: <L>4.1%</L>, note: 'قيمة نموذجية', tone: 'ok' },
    cpt: { v: <span className="hq-two-l"><span>مصر <L>{cpt(egRows, 'EGP')}</L></span><span>دولي <L>{cpt(inRows, 'USD')}</L></span></span>, note: 'تكلفة مباشرة ÷ معاملات العينة' },
    fail: { v: <L>{failRate.toFixed(1)}%</L>, note: '100 − متوسط نجاح الوكلاء' },
    exc: { v: <L>{exceptions}</L>, note: 'مهام معلقة أو مصعدة' },
    pend: { v: <L>{pending}</L>, note: 'بتتغير لما تقرر في تاب الموافقات' },
    prof: { v: <>{worst.id}</>, note: `أقل عميل ربحية: ${worst.name} (${pct((worst.mrr - worst.cost) / worst.mrr)})`, tone: 'warn' },
  };
  return (
    <section className="hq-card2" aria-label="مؤشرات المؤسس">
      <h2 className="hq-h2">مؤشرات المؤسس (القسم 13)</h2>
      <ul className="hq-kpi11">
        {KPI_SPEC.map((k) => (
          <li key={k.id} data-tone={val[k.id].tone}>
            <span className="hq-kpi-top">
              <span className="hq-kpi-l">{k.en}<span className="hq-kpi-ar"> · {k.ar}</span></span>
              <span className="hq-freq" data-f={k.freq}>{k.freq}</span>
            </span>
            <span className="hq-kpi-v hq-kpi-v-sm">{val[k.id].v}</span>
            <span className="hq-kpi-sub">{val[k.id].note}</span>
            {k.target && <span className="hq-kpi-target">{k.target}</span>}
          </li>
        ))}
      </ul>
      <p className="hq-hint">الوثيقة بتقول إن المؤشرات لازم تيجي من قاعدة البيانات الفعلية، مش من كلام الوكلاء عن نفسهم. هنا قيم نموذجية محسوبة من عينة العملاء، والمؤشر اللي مفيش له رقم متعلّم «غير مقاس».</p>
    </section>
  );
}
