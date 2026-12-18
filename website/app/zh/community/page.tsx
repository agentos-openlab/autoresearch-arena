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

export default function ChineseCommunityPage() {
  return (
    <main className="container page">
      <PageIntro label="02 / 社区结果" title="社区排行榜">
        用当前 Arena runner 提交的快照后运行。它们不属于冻结的论文快照，只在同一任务与协议内比较。
      </PageIntro>
      <Notice>
        <strong>快照后社区结果 · 2026 年 12 月 18 日。</strong> {community.meta.note}
      </Notice>
      <section className="leader-section">
        <div className="leader-section-title">
          <div>
            <span className="index">01 / 结果</span>
            <h2>{community.meta.framework}</h2>
          </div>
          <p>适配器 pin 于 {community.meta.adapterPinnedCommit.slice(0, 12)} · 共 {rows.length} 项任务结果。</p>
        </div>
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>任务</th>
                <th>模型</th>
                <th>指标</th>
                <th>得分</th>
                <th>方向</th>
                <th>状态</th>
                <th>运行</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.id}>
                  <td><b>{taskNames[row.taskId] ?? row.taskId}</b></td>
                  <td>{row.model}</td>
                  <td>{row.metric}</td>
                  <td>{row.displayValue}</td>
                  <td>{row.direction === 'lower' ? '↓ 越低越好' : '↑ 越高越好'}</td>
                  <td>{row.status === 'verified' ? '已核验' : '框架自报'}</td>
                  <td><code>{row.runId.slice(0, 12)}</code></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="section-note">
          得分按运行精度展示。BabyLM 困惑度为框架自报，不参与排名。原始运行目录不入库；每行给出 run id 与评分来源。
        </p>
      </section>
    </main>
  );
}
