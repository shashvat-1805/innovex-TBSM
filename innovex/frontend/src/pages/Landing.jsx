import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { get } from '../api'
import { useAuth } from '../auth'
import { Logo } from '../components/Layout'
import '../landing.css'
import Aurora from '../reactbits/Aurora'
import BlurText from '../reactbits/BlurText'
import CountUp from '../reactbits/CountUp'
import FadeContent from '../reactbits/FadeContent'
import GradientText from '../reactbits/GradientText'
import LogoLoop from '../reactbits/LogoLoop'
import Particles from '../reactbits/Particles'
import RotatingText from '../reactbits/RotatingText'
import ShinyText from '../reactbits/ShinyText'
import SpotlightCard from '../reactbits/SpotlightCard'
import StarBorder from '../reactbits/StarBorder'

const SECTORS = [
  ['🏛️', 'Government'], ['🏢', 'Corporates'], ['🏥', 'Hospitals'], ['🎓', 'Universities'], ['🏭', 'Manufacturing'],
  ['🌾', 'Agriculture'], ['🚚', 'Logistics'], ['🌱', 'Sustainability'], ['🏙️', 'Smart Cities'], ['🤝', 'NGOs'],
]

const Icon = ({ d }) => <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d={d} /></svg>
const IC = {
  spark: 'M12 3l2.2 6.8L21 12l-6.8 2.2L12 21l-2.2-6.8L3 12l6.8-2.2z',
  target: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 16a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM12 12h.01',
  doc: 'M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9zM14 3v6h6M8 13h8M8 17h5',
  shield: 'M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10zM9 12l2 2 4-4',
  pulse: 'M3 12h4l3-8 4 16 3-8h4',
  coin: 'M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20zM15 9.5a3 3 0 0 0-3-1.5c-1.7 0-3 .9-3 2s1.3 1.6 3 2 3 .9 3 2-1.3 2-3 2a3 3 0 0 1-3-1.5M12 6v2M12 16v2',
  rocket: 'M5 15c-1.5 1.3-2 5-2 5s3.7-.5 5-2M14 4l6 6-8 8-6-6zM14 4c2-1 5-1 6 0 1 1 1 4 0 6',
  cube: 'M21 16V8l-9-5-9 5v8l9 5zM3.3 7L12 12l8.7-5M12 22V12',
}

function MiniRing({ v, c = '#3ddc97' }) {
  const r = 17, C = 2 * Math.PI * r
  return (
    <svg width="44" height="44" viewBox="0 0 44 44" aria-hidden="true">
      <circle cx="22" cy="22" r={r} fill="none" stroke="rgba(255,255,255,.1)" strokeWidth="4" />
      <circle cx="22" cy="22" r={r} fill="none" stroke={c} strokeWidth="4" strokeLinecap="round" strokeDasharray={`${(C * v) / 100} ${C}`} transform="rotate(-90 22 22)" />
      <text x="22" y="26" textAnchor="middle" fontSize="11" fontWeight="700" fill="#fff" fontFamily="Space Grotesk">{v}</text>
    </svg>
  )
}

export default function Landing() {
  const { user } = useAuth()
  const [stats, setStats] = useState(null)
  const [scrolled, setScrolled] = useState(false)
  const [previewIn, setPreviewIn] = useState(false)
  const previewRef = useRef(null)

  useEffect(() => {
    get('/public/stats').then(setStats).catch(() => {})
    const onScroll = () => setScrolled(window.scrollY > 20)
    window.addEventListener('scroll', onScroll, { passive: true })
    const io = new IntersectionObserver(([e]) => e.isIntersecting && setPreviewIn(true), { threshold: 0.25 })
    if (previewRef.current) io.observe(previewRef.current)
    return () => { window.removeEventListener('scroll', onScroll); io.disconnect() }
  }, [])

  const demo = user ? '/app' : '/login'
  const card = { theme: 'dark', spotlightColor: 'rgba(245, 165, 36, 0.22)', className: 'mk-card', style: { '--spotlight-card-surface': '#0b1528' } }

  return (
    <div className="mk">
      {/* ---------- NAV ---------- */}
      <nav className={`mk-nav ${scrolled ? 'scrolled' : ''}`} aria-label="Main">
        <Link to="/" className="mk-brand"><Logo size={28} />INNOVEX</Link>
        <div className="links">
          <a href="#journey">How it works</a><a href="#ai">AI layer</a><a href="#trust">Trust</a><a href="#governance">Governance</a><a href="#faq">FAQ</a>
        </div>
        <div style={{ display: 'flex', gap: 8 }}>
          {user ? <Link className="mk-btn primary" to="/app">Open dashboard →</Link> : <>
            <Link className="mk-btn" to="/login" style={{ border: 0, background: 'transparent' }}>Sign in</Link>
            <Link className="mk-btn primary" to="/register">Get started</Link>
          </>}
        </div>
      </nav>

      {/* ---------- HERO ---------- */}
      <header className="mk-hero">
        <Aurora className="aurora-bg" colorStops={['#1e3a8a', '#f5a524', '#0e7490']} amplitude={1.1} blend={0.55} speed={0.6} height={0.5} layers={2} glow={0.5} />
        <div className="mk-grid-bg" />
        <div className="mk-wrap mk-hero-inner">
          <div className="mk-pill"><b>NEW</b><ShinyText text="Innovation Passport — verified impact for every startup" color="#a9b8cc" shineColor="#ffffff" speed={3} /></div>
          <h1 className="mk-h1"><BlurText text="Discover innovation. Prove it works." delay={90} animateBy="words" direction="top" /></h1>
          <div className="mk-rot-line">
            <span>Scale it across</span>
            <RotatingText texts={['Government', 'Hospitals', 'Smart Cities', 'Universities', 'Factories', 'Agriculture']} mainClassName="mk-rot"
              staggerFrom="last" staggerDuration={0.025} rotationInterval={2400} splitBy="characters" />
          </div>
          <p className="mk-lead">INNOVEX is the innovation operating system for organizations: post a real problem, let AI find and rank the right startups, run a controlled pilot, verify the impact — and turn success into a procurement-ready decision.</p>
          <div className="mk-ctas">
            <StarBorder as={Link} to={demo} className="mk-star" color="#f5a524" radius={13} backgroundColor="#0b1528" textColor="#ffffff" style={{ padding: '13px 24px', fontWeight: 600 }}>Launch the live demo →</StarBorder>
            <Link className="mk-btn lg" to="/register">Post your first problem</Link>
          </div>
          <div className="mk-trust"><span>Works without an AI key</span><span>Human approval on every decision</span><span>Full audit trail</span></div>
        </div>

        <div ref={previewRef} className={`mk-wrap mk-preview ${previewIn ? 'in' : ''}`}>
          <div className="mk-float f1"><div className="k">● Verified impact</div><b>−30.3%</b>processing time</div>
          <div className="mk-float f2"><div className="k">✦ AI match</div><b>94%</b>VisionAI · same industry</div>
          <div className="mk-float f3"><div className="k">Scale advisor</div><b>SCALE</b>3-yr ROI 77%</div>
          <div className="mk-frame">
            <div className="bar"><i /><i /><i /><span>innovex.app / pilots / warehouse-processing</span></div>
            <img src="/preview-pilot.webp" alt="INNOVEX pilot dashboard showing verified impact, KPI chart and AI scale recommendation" width="1440" height="900" loading="eager" />
          </div>
        </div>
      </header>

      {/* ---------- SECTORS ---------- */}
      <section className="mk-marquee">
        <div className="cap">One platform for every organization that adopts technology</div>
        <LogoLoop logos={SECTORS.map(([e, t]) => ({ node: <span className="mk-sector"><em>{e}</em>{t}</span>, title: t }))} speed={45} gap={14} logoHeight={44} fadeOut fadeOutWidth={0.15} pauseOnHover ariaLabel="Sectors served" />
      </section>

      {/* ---------- STATS ---------- */}
      <section className="mk-wrap" style={{ paddingTop: 60 }}>
        <FadeContent blur duration={0.9}>
          <div className="mk-stats">
            {[
              [stats?.challenges, 'challenges posted on the platform', ''],
              [stats?.innovators, 'startups, MSMEs & labs onboarded', ''],
              [stats ? stats.completed_pilots + stats.failed_pilots + stats.active_pilots : null, 'real-world pilots tracked', ''],
              [stats?.avg_verified_impact, 'average verified improvement', '%'],
            ].map(([v, l, s]) => (
              <div key={l}><div className="n">{v === null || v === undefined ? '—' : <CountUp to={v} decimals={Number.isInteger(v) ? 0 : 1} suffix={s} duration={1.6} />}</div><div className="l">{l}</div></div>
            ))}
          </div>
        </FadeContent>
      </section>

      {/* ---------- JOURNEY ---------- */}
      <section className="mk-sec" id="journey">
        <div className="mk-wrap">
          <FadeContent className="mk-head" duration={0.8}>
            <div className="mk-eyebrow">Problem → Solution → Proof</div>
            <h2 className="mk-h2">Don't buy a product.<br />Buy a proven outcome.</h2>
            <p className="mk-sub">Six stages take an organization from a messy problem statement to a verified, scalable solution — with AI assisting at every step and people making every decision.</p>
          </FadeContent>
          <FadeContent className="mk-journey" stagger={0.08} duration={0.7}>
            <SpotlightCard {...card}><div className="stage">01 · POST A PROBLEM</div><h3>Challenge Copilot</h3><p>Describe the problem in plain words. AI turns it into a measurable challenge.</p>
              <div className="mk-mini"><code>"Our warehouses take too long to process incoming goods."</code>
                <div className="r" style={{ marginTop: 8 }}><span>Target</span><span className="m">−25% processing time</span></div>
                <div className="r"><span>Pilot · Budget</span><span className="m">60 days · ₹5–10L</span></div></div></SpotlightCard>
            <SpotlightCard {...card}><div className="stage">02 · AI FINDS SOLUTIONS</div><h3>Solution Matcher</h3><p>Ranks every innovator — and explains why, not just a number.</p>
              <div className="mk-mini">{[['VisionAI', 94], ['RoboFlux', 88], ['TrackX', 79]].map(([n, v]) => <div className="r" key={n}><span>{n}</span><span className="bar"><i style={{ width: `${v}%` }} /></span><span className="m">{v}%</span></div>)}</div></SpotlightCard>
            <SpotlightCard {...card}><div className="stage">03 · EVALUATE</div><h3>Experts + AI</h3><p>Seven criteria, AI-suggested scores, risk register and red-team questions.</p>
              <div className="mk-mini"><div className="mk-tagrow">{['Innovation', 'Feasibility', 'Cost', 'Security', 'Scalability', 'Team', 'Impact'].map((t, i) => <span key={t} className={i % 3 === 0 ? 'on' : ''}>{t}</span>)}</div></div></SpotlightCard>
            <SpotlightCard {...card}><div className="stage">04 · PILOT</div><h3>Controlled trial</h3><p>Baseline, target and live KPIs — recorded by the adopter, not the vendor.</p>
              <div className="mk-mini"><div className="r"><span>Baseline</span><span className="m">46 min/truck</span></div><div className="r"><span>Day 45</span><span className="m">32.6 min/truck</span></div><div className="r"><span>Status</span><span className="m" style={{ color: '#3ddc97' }}>on track</span></div></div></SpotlightCard>
            <SpotlightCard {...card}><div className="stage">05 · PROVE IT</div><h3>Verified impact</h3><p>Promised vs measured, independently validated and linked to evidence.</p>
              <div className="mk-mini"><div className="verified">● VERIFIED IMPACT</div><div className="big">30.3% faster</div><div style={{ color: "#94a6bf" }}>₹13.9L projected annual savings · 93% satisfaction</div></div></SpotlightCard>
            <SpotlightCard {...card}><div className="stage">06 · SCALE</div><h3>Procure & roll out</h3><p>Rollout plan, cost, ROI and a complete procurement decision package.</p>
              <div className="mk-mini"><div className="r"><span>Recommendation</span><span className="m" style={{ color: '#3ddc97' }}>SCALE</span></div><div className="r"><span>Rollout</span><span className="m">3 phases · 24 weeks</span></div></div></SpotlightCard>
          </FadeContent>
        </div>
      </section>

      {/* ---------- AI BENTO ---------- */}
      <section className="mk-sec" id="ai" style={{ paddingTop: 20 }}>
        <div className="mk-wrap">
          <FadeContent className="mk-head center" duration={0.8}>
            <div className="mk-eyebrow">The AI layer</div>
            <h2 className="mk-h2">Not a chatbot bolted on.<br /><GradientText colors={['#ffcf70', '#f5a524', '#3ddc97', '#7c8cff', '#ffcf70']} animationSpeed={6}>Intelligence at every step.</GradientText></h2>
            <p className="mk-sub">Explainable, deterministic models run out of the box. Connect Claude or any OpenAI-compatible model and every module gets sharper — with outputs validated before they're used.</p>
          </FadeContent>
          <FadeContent className="mk-bento" stagger={0.06} duration={0.7}>
            <SpotlightCard {...card} className="mk-card s4"><div className="ico"><Icon d={IC.target} /></div><h3>Solution Matcher</h3><p>Semantic problem fit, technology, sector, budget, maturity and verified track record — weighted, transparent and explained in plain language.</p>
              <div className="mk-ring-row"><div><MiniRing v={94} /><span>VisionAI</span></div><div><MiniRing v={88} c="#f5a524" /><span>RoboFlux</span></div><div><MiniRing v={79} c="#7c8cff" /><span>TrackX</span></div></div>
              <div className="mk-why"><span>Same industry · same technology</span><span>Similar deployments · within budget</span></div></SpotlightCard>
            <SpotlightCard {...card} className="mk-card s2"><div className="ico g"><Icon d={IC.spark} /></div><h3>Challenge Copilot</h3><p>From a paragraph to KPIs, targets, budget, pilot length and success criteria in seconds.</p></SpotlightCard>
            <SpotlightCard {...card} className="mk-card s2"><div className="ico i"><Icon d={IC.doc} /></div><h3>Proposal Analyzer</h3><p>Strengths, weaknesses, missing evidence and AI-suggested scores on seven criteria.</p></SpotlightCard>
            <SpotlightCard {...card} className="mk-card s2"><div className="ico"><Icon d={IC.shield} /></div><h3>Risk Copilot + Red-Team</h3><p>Cybersecurity, data privacy, lock-in, unrealistic claims — plus the hard questions to ask.</p></SpotlightCard>
            <SpotlightCard {...card} className="mk-card s2"><div className="ico g"><Icon d={IC.pulse} /></div><h3>Pilot Analyst</h3><p>Trend, projection, budget burn and alerts while the pilot is running.</p></SpotlightCard>
            <SpotlightCard {...card} className="mk-card s3"><div className="ico i"><Icon d={IC.coin} /></div><h3>Impact Calculator</h3><p>Measured improvement, annual savings, ROI and payback — every claim linked to evidence in an impact ledger.</p></SpotlightCard>
            <SpotlightCard {...card} className="mk-card s3"><div className="ico g"><Icon d={IC.rocket} /></div><h3>Scale Advisor</h3><p>Scale, extend, modify or stop — with a rollout plan. Always confirmed by a human.</p><div className="mk-decision" style={{ marginTop: 14 }}>SCALE ✓</div></SpotlightCard>
            <SpotlightCard {...card} className="mk-card s6" style={{ ...card.style, gridColumn: '1 / -1', minHeight: 0 }}>
              <div style={{ display: 'flex', gap: 24, alignItems: 'center', flexWrap: 'wrap' }}><div className="ico" style={{ margin: 0 }}><Icon d={IC.cube} /></div>
                <div style={{ flex: 1, minWidth: 260 }}><h3 style={{ margin: 0 }}>Pilot Simulator — your innovation digital twin</h3><p>Before spending a rupee: Monte-Carlo projections of 30, 60 and 90-day pilots, calibrated with each startup's verified history.</p></div>
                <Link to={demo} className="mk-btn">Try it in the demo →</Link></div></SpotlightCard>
          </FadeContent>
        </div>
      </section>

      {/* ---------- TRUST LAYER ---------- */}
      <section className="mk-sec" id="trust">
        <div className="mk-wrap mk-split">
          <FadeContent duration={0.8}>
            <div className="mk-eyebrow">The trust layer</div>
            <h2 className="mk-h2">“Our product saves 30%”<br />becomes a verified fact.</h2>
            <p className="mk-sub">Every pilot adds to a startup's Innovation Passport — a public record of measured, independently validated results that travels with them to the next organization.</p>
            <ul className="mk-list">
              <li><i>✓</i><div><b>Evidence, not claims</b><span>KPIs are recorded by the adopting organization and validated by independent evaluators.</span></div></li>
              <li><i>✓</i><div><b>Failure Vault</b><span>Failed pilots and why they failed — so nobody repeats the same mistake.</span></div></li>
              <li><i>✓</i><div><b>Cross-organization reuse</b><span>"47 other organizations have similar problems" — proven solutions spread faster.</span></div></li>
            </ul>
          </FadeContent>
          <FadeContent duration={0.9} blur delay={0.1}>
            <div className="mk-passport">
              <div className="top"><div><div className="lv">Innovation Passport · Platinum</div><div className="nm">VisionAI</div></div><div className="ts"><span>88</span></div></div>
              <div className="kv">
                {[['Verified pilots', '7'], ['Successful', '6'], ['Average impact', '27%'], ['Independent validations', '5'], ['Government deployments', '2'], ['Security status', 'Verified']].map(([k, v]) => <div key={k}><small>{k}</small><b>{v}</b></div>)}
              </div>
              <div className="seal">INNOVEX-verified: 27% average measured improvement across 6 pilots</div>
            </div>
          </FadeContent>
        </div>
      </section>

      {/* ---------- GOVERNANCE ---------- */}
      <section className="mk-sec" id="governance" style={{ paddingTop: 20 }}>
        <div className="mk-wrap">
          <FadeContent className="mk-head" duration={0.8}>
            <div className="mk-eyebrow">Built for public procurement</div>
            <h2 className="mk-h2">Transparent by design.</h2>
            <p className="mk-sub">Designed around the realities of government and enterprise adoption — accountability, security and an auditable path from pilot to purchase.</p>
          </FadeContent>
          <FadeContent className="mk-gov" stagger={0.06} duration={0.6}>
            {[['👤', 'Human in the loop', 'AI recommends. Evaluators score, owners decide, and every override is recorded.'],
              ['🧾', 'Complete audit trail', 'Every login, evaluation, measurement, decision and export is logged.'],
              ['🔐', 'Security & privacy', 'Role-based access, hashed passwords, DPDP-aware risk checks, India-hosting prompts.'],
              ['📦', 'Procurement-ready', 'Successful pilots generate the decision package for the next procurement step.']].map(([i, t, d]) => <div key={t}><span className="gi">{i}</span><b>{t}</b><span>{d}</span></div>)}
          </FadeContent>
        </div>
      </section>

      {/* ---------- FAQ ---------- */}
      <section className="mk-sec" id="faq" style={{ paddingTop: 20 }}>
        <div className="mk-wrap">
          <div className="mk-head center"><div className="mk-eyebrow">FAQ</div><h2 className="mk-h2">Questions, answered.</h2></div>
          <div className="mk-faq">
            {[['Does it only work for government?', 'No. The government procurement workflow is one implementation of a broader innovation adoption platform. Any organization that has a problem, evaluates external solutions, runs pilots and adopts technology can use INNOVEX — corporates, hospitals, universities, NGOs and smart cities.'],
              ['Do I need an AI API key?', 'No. Every AI module runs on a built-in, explainable engine. Adding a Claude or OpenAI-compatible key makes the narrative outputs richer; scores and recommendations stay validated and transparent.'],
              ['Who makes the final decision?', 'People do. AI suggests scores, flags risks and recommends Scale / Extend / Modify / Stop — evaluators and the challenge owner approve, and the audit trail records it.'],
              ['How is impact verified?', 'The adopting organization records KPI measurements against a baseline, the vendor can only add milestones and evidence, and an independent evaluator validates the results before they count towards a Passport.'],
              ['Can startups see opportunities automatically?', 'Yes. Challenge auto-matching ranks open challenges for each innovator, and an AI pre-check shows what evaluators will flag before a proposal is submitted.']].map(([q, a]) => <details key={q}><summary>{q}</summary><p>{a}</p></details>)}
          </div>
        </div>
      </section>

      {/* ---------- CTA ---------- */}
      <section className="mk-wrap">
        <div className="mk-cta">
          <Particles className="pbg" particleColors={['#ffffff', '#f5a524', '#3ddc97']} particleCount={180} particleSpread={10} speed={0.08} particleBaseSize={80} moveParticlesOnHover alphaParticles disableRotation={false} />
          <div className="mk-eyebrow" style={{ justifyContent: 'center' }}>Start today</div>
          <h2 className="mk-h2">Scale what <GradientText colors={['#ffcf70', '#f5a524', '#3ddc97', '#ffcf70']} animationSpeed={5}>actually works.</GradientText></h2>
          <p className="mk-sub" style={{ margin: '0 auto' }}>Explore the full platform with demo accounts for a government department, a hospital, a smart city, startups and evaluators.</p>
          <div className="mk-ctas">
            <Link className="mk-btn primary lg" to={demo}>Launch the live demo →</Link>
            <Link className="mk-btn lg" to="/register">Create an account</Link>
          </div>
        </div>
      </section>

      {/* ---------- FOOTER ---------- */}
      <footer className="mk-wrap mk-foot">
        <div className="cols">
          <div><div className="mk-brand" style={{ marginBottom: 12 }}><Logo size={28} />INNOVEX</div><p style={{ color: '#94a6bf', maxWidth: 340 }}>Where organizations discover innovation, test it in the real world, prove its impact, and scale what works.</p></div>
          <div><h4>Platform</h4><a href="#journey">How it works</a><a href="#ai">AI layer</a><a href="#trust">Innovation Passport</a></div>
          <div><h4>For</h4><Link to="/register">Organizations</Link><Link to="/register">Startups & MSMEs</Link><Link to="/register">Evaluators</Link></div>
          <div><h4>Product</h4><Link to={demo}>Live demo</Link><a href="/docs">API docs</a><a href="#faq">FAQ</a></div>
        </div>
        <div className="legal"><span>© {new Date().getFullYear()} INNOVEX. Innovation discovery, pilot &amp; procurement platform.</span><span>Discover · Evaluate · Pilot · Prove · Procure · Scale</span></div>
      </footer>
    </div>
  )
}
