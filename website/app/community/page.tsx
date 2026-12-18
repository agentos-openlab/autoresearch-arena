import { PageIntro, Notice } from '@/components/shared';
import community from '@/data/community.json';

type CommunityItem = {
  id: string;
  taskId: string;
  metric: string;
  direction: 'lower' | 'higher';
  value: number;
  displayValue: string;
  model: string;
  status: 'verified' | 'self_reported';
  runId: string;
  scoreSource: string;
  split: string;
};

const taskNames: Record<string, string> = {
  arc: 'ARC-WBE-2026',
  babylm: 'BabyLM-10M',
  mc: 'MountainCar-Continuous',
  psydef: 'PsyDefDetect',
  tdc: 'TDC-ADMET-Tox',
};

const rows = community.items as CommunityItem[];

export default function CommunityPage() {
  return (
    <main className="container page">
      <PageIntro label="02 / COMMUNITY RESULTS" title="Community leaderboard">
        Post-snapshot runs submitted with the current Arena runner. They are not part of the frozen
        paper snapshot and are compared only within the same task and protocol.
      </PageIntro>
      <Notice>
        <strong>Post-snapshot community results · 18 December 2026.</strong> {community.meta.note}
      </Notice>
      <section className="leader-section">
        <div className="leader-section-title">
          <div>
            <span className="index">01 / RESULTS</span>
            <h2>{community.meta.framework}</h2>
          </div>
          <p>
            Adapter pinned at {community.meta.adapterPinnedCommit.slice(0, 12)} · {rows.length} task
            result(s).
          </p>
        </div>
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>TASK</th>
                <th>MODEL</th>
                <th>METRIC</th>
                <th>SCORE</th>
                <th>DIRECTION</th>
                <th>STATUS</th>
                <th>RUN</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.id}>
                  <td><b>{taskNames[row.taskId] ?? row.taskId}</b></td>
                  <td>{row.model}</td>
                  <td>{row.metric}</td>
                  <td>{row.displayValue}</td>
                  <td>{row.direction === 'lower' ? '↓ lower' : '↑ higher'}</td>
                  <td>{row.status === 'verified' ? 'verified' : 'self-reported'}</td>
                  <td><code>{row.runId.slice(0, 12)}</code></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="section-note">
          Scores are reported at their run precision. BabyLM perplexity is framework self-reported and
          is not ranked. Raw run directories stay outside the repository; each row carries its run id
          and score source.
        </p>
      </section>
    </main>
  );
}
