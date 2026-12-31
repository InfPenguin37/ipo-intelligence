import {Action,Back} from "./shared"

const topics = {benchmark:"Listing gains",freshness:"Updates and gaps",coverage:"Sources and terms",forecasts:"Forecasts"}
export function Guide() {
  return <>
    <Back/><h1 className="detail-head">Methodology</h1>
    <div className="guide">
      <nav aria-label="Topics" className="panel pad">{Object.entries(topics).map(([key,name])=>
        <Action key={key} href={"#/methodology?topic="+key}>{name}</Action>)}</nav>
      <article className="panel">
        <section id="benchmark" tabIndex={-1} className="stack"><h2>Listing gains</h2>
          <p>Subtract the final issue price paid per allotted share from the exchange opening price. Divide that difference by the final issue price and multiply by 100 for the percentage.</p>
          <div className="notice info"><h3>Worked example</h3>
            <p className="formula">₹120 − ₹98 = +₹22</p><p>Per share · +22.45% at the opening</p></div>
          <p>NSE is the benchmark for NSE and dual listings. BSE is used only for confirmed BSE-only listings. An unconfirmed venue or missing benchmark opening price leaves the result pending. Closing prices and price band endpoints cannot substitute.</p>
          <p>Gains, losses and flat results follow the sign of the rupee difference. A zero issue price leaves the percentage undefined. Mean and median include only defined percentages. Display rounding never changes the published figures.</p>
          <p>History shows the current verified result for each IPO, including past offers outside discovery. Due pending covers unresolved listings scheduled through the data cutoff in India, excluding postponed, suspended and withdrawn offers. The overall figures cover the whole file.</p>
          <Action href="#/results">Listing results</Action>
        </section>
        <section id="freshness" tabIndex={-1} className="stack"><h2>Updates and gaps</h2>
          <p>All dates use Indian Standard Time (IST). Open refers to the scheduled bidding dates at the data cutoff. A documented session runs from its opening instant up to, but excluding, its close. Broker availability is unknown.</p>
          <p>A complete calendar is expected daily from 07:00, with grace until 07:30. Before then the previous day’s check counts. Partial means incomplete coverage. A failed attempt may follow a complete check. Overdue means the required complete check is missing.</p>
          <p>Subscription readings are expected every 30 minutes during eligible sessions. A reading aged 45 minutes or more within a documented session is stale. Outside a known session you see the last reported reading. A carried value retains its earlier source and observation time when a later report omits it.</p>
          <p>Opening, daily close and final close are milestones. An event can serve both close roles. A gap means no published reading. Missed observations stay missing. Checking for updates reads the published file only. Offline data may change or be withdrawn before you reconnect.</p>
        </section>
        <section id="coverage" tabIndex={-1} className="stack"><h2>Sources and terms</h2>
          <p>This preview uses fictional sources. A permitted fact may be entered by an operator. Attribution identifies the supplied source without exposing private evidence. Observed means when a value was seen, recorded means when it was ingested. Source publication can precede both.</p>
          <p>The cutoff sets the scope of the data. Publication marks when the file was produced and activation when it became current. Earlier formats may omit activation or individual calendar times. Updates replace prior values. Only the current version is shown.</p>
          <p>Not reported means the evidence is missing. Not available for publication means it is withheld. A zero is a reported value. Subscription multiples compare bids with shares offered in a category. Retail covers individual retail investors, QIB means qualified institutional buyers and NII means non-institutional investors.</p>
          <p>Issue size is the offer amount. One crore is ten million. PAT means profit after tax. Financials may cover different periods, the company alone (standalone) or its group (consolidated). Compare only like periods, units and scope.</p>
        </section>
        <section id="forecasts" tabIndex={-1} className="stack"><h2>Forecasts</h2>
          <p>Forecasts and forecast accuracy are unavailable while the method is evaluated. Subscription demand describes reported bids. A verified opening gain is an observed outcome. Neither predicts a future gain or recommends an investment.</p>
          <Action href="#/">Back to Home</Action>
        </section>
      </article>
    </div>
  </>
}
