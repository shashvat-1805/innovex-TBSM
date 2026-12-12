import { Link } from 'react-router-dom'
import '../landing.css'
import BlurText from '../reactbits/BlurText'
import Particles from '../reactbits/Particles'
import { Logo } from './Layout'

export default function AuthShell({ title, children }) {
  return (
    <div className="au">
      <aside className="au-art">
        <Particles className="pbg" particleColors={['#ffffff', '#f5a524', '#3ddc97']} particleCount={160} particleSpread={11} speed={0.06} particleBaseSize={70} moveParticlesOnHover alphaParticles />
        <Link to="/" className="mk-brand" style={{ color: '#fff', textDecoration: 'none' }}><Logo size={30} />INNOVEX</Link>
        <div>
          <h2><BlurText text={title} delay={70} animateBy="words" direction="bottom" /></h2>
          <p className="q">Post real problems, discover the right innovators with AI, run controlled pilots and scale only what is proven to work.</p>
          <div className="au-chips">
            <span><b>94%</b> AI match</span><span><b>−31%</b> verified impact</span><span><b>SCALE</b> human-approved</span>
          </div>
        </div>
        <div className="small" style={{ color: '#5f7290' }}>Discover · Evaluate · Pilot · Prove · Procure · Scale</div>
      </aside>
      <main className="au-form"><div className="au-card">{children}</div></main>
    </div>
  )
}
