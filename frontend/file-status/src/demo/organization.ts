/**
 * The demonstration's organization and workforce, derived from the approved
 * blueprint the File already carries.
 *
 * `../blueprint` is the synchronized copy of `frontend/src/blueprint.ts`, written
 * by `backend/scripts/sync_file_sources.py`; it is the approved organizational
 * blueprint and the only source for these records. Nothing below restates it:
 * the seven divisions come from `DIVISIONS`, the 83 roles from `ROLES` and the
 * six agents from `AGENTS`, read at module load. Change the blueprint and this
 * changes with it.
 *
 * What the blueprint does not state stays empty rather than being filled in. A
 * role's manager is recorded there as a label (or as a role id), never as an
 * invented id; an agent's job specification is not recorded at all, so those
 * fields are null and the registry screens say the field is not recorded.
 */
import { AGENTS, DIVISIONS, ROLES, roleById } from '../blueprint';
import type {
  AgentInstanceRow,
  AgentRow,
  AgentVersionRow,
  DepartmentRow,
  PositionRow,
  ReportingRelationshipRow,
} from '../api/types';

export const DEMO_ORGANIZATION_ID = 'demo-org';

const DAY = 86_400_000;
const daysAgo = (days: number) => new Date(Date.now() - days * DAY).toISOString();

/** The blueprint's own division ids, so a screen and the board agree on the code. */
const divisionIds = new Set(DIVISIONS.map((division) => division.id));

/** A department head is the agent that holds the division's chief role, if one does. */
function headAgentFor(chiefRoleId: string): string | null {
  return roleById(chiefRoleId)?.agent ?? null;
}

/** `reportsTo` holds either a role id or a free-text label; only the id is resolvable. */
function managerFor(reportsTo: string): { manager_role_id: string | null; manager_label: string | null } {
  const known = roleById(reportsTo);
  if (known) return { manager_role_id: known.id, manager_label: null };
  return { manager_role_id: null, manager_label: reportsTo };
}

export function demoDepartments(): DepartmentRow[] {
  return DIVISIONS.map((division) => ({
    id: division.id,
    organization_id: DEMO_ORGANIZATION_ID,
    department_code: division.id.toUpperCase(),
    department_name: division.ar,
    description: `${division.en} — ${division.roles} دور، ${division.active} نشط في المرحلة 1.`,
    parent_department_id: null,
    head_agent_role_id: headAgentFor(division.chief),
    status: 'active',
  }));
}

export function demoPositions(): PositionRow[] {
  const chiefs = new Set(DIVISIONS.map((division) => division.chief));
  return ROLES.map((role) => ({
    id: role.id,
    department_id: role.div,
    code: role.id,
    title: role.ar,
    is_department_head: chiefs.has(role.id),
    status: role.active ? 'active' : 'inactive',
  }));
}

export function demoReportingRelationships(): ReportingRelationshipRow[] {
  return ROLES.map((role) => {
    const manager = managerFor(role.reportsTo);
    return {
      id: `rel-${role.id}`,
      subordinate_role_id: role.id,
      manager_role_id: manager.manager_role_id,
      manager_label: manager.manager_label,
      relationship_type: 'line',
    };
  });
}

export function demoAgents(): AgentRow[] {
  return AGENTS.map((agent) => {
    const held = agent.roles.map((roleId) => roleById(roleId)).filter((role) => role !== null);
    const primary = held[0] ?? null;
    return {
      id: agent.id,
      agent_code: agent.id,
      agent_name: agent.ar,
      job_title: primary?.en ?? agent.ar,
      department_id: primary?.div ?? DIVISIONS[0].id,
      role_version: 'v1',
      // The blueprint records the status in Arabic and records no other state.
      status: agent.status === 'نشط' ? 'active' : 'suspended',
      // The blueprint records no job specification for an agent. These stay empty
      // rather than being invented; the registry screen says the field is not held.
      mission: null,
      responsibilities: null,
      inputs: null,
      outputs: null,
      tools: null,
      authority: null,
      prohibitions: null,
      restrictions: null,
      escalation: null,
      manager_agent_code: null,
      reports_to_label: null,
    };
  });
}

/**
 * Operational records the blueprint does not define: version history and running
 * instances. They are synthetic, attached to the blueprint's own agent ids, and
 * say nothing about any real deployment.
 */
export function demoAgentVersions(): Record<string, AgentVersionRow[]> {
  return {
    'AG-01': [
      {
        id: 'demo-ver-ag01-1',
        version_number: 1,
        status: 'approved',
        approved_at: daysAgo(60),
        system_prompt: 'نسخة تجريبية: تنسّق جدول مكتب المؤسس وتجمع طلبات الموافقة.',
        configuration: { model: 'demo', max_attempts: 1 },
        created_at: daysAgo(61),
      },
    ],
    'AG-04': [
      {
        id: 'demo-ver-ag04-2',
        version_number: 2,
        status: 'approved',
        approved_at: daysAgo(40),
        system_prompt: 'نسخة تجريبية: تحوّل المعاملات إلى مسودات قيود متوازنة فقط.',
        configuration: { model: 'demo', max_attempts: 2 },
        created_at: daysAgo(41),
      },
      {
        id: 'demo-ver-ag04-1',
        version_number: 1,
        status: 'retired',
        approved_at: daysAgo(120),
        system_prompt: 'نسخة تجريبية أقدم.',
        configuration: { model: 'demo', max_attempts: 1 },
        created_at: daysAgo(121),
      },
    ],
  };
}

export function demoAgentInstances(tenantIds: { waha: string; delta: string }): AgentInstanceRow[] {
  return [
    {
      id: 'demo-inst-1',
      agent_role_id: 'AG-04',
      agent_version_id: 'demo-ver-ag04-2',
      tenant_id: tenantIds.waha,
      name: 'نسخة الواحة',
      status: 'active',
      used_by_runtime: true,
    },
    {
      id: 'demo-inst-2',
      agent_role_id: 'AG-04',
      agent_version_id: 'demo-ver-ag04-1',
      tenant_id: tenantIds.delta,
      name: 'نسخة الدلتا',
      status: 'active',
      used_by_runtime: true,
    },
    {
      id: 'demo-inst-3',
      agent_role_id: 'AG-01',
      agent_version_id: 'demo-ver-ag01-1',
      tenant_id: null,
      name: 'نسخة مشتركة',
      status: 'suspended',
      used_by_runtime: false,
    },
  ];
}

/** Every division id a role, a position or a budget may reference. */
export const DEMO_DIVISION_IDS: string[] = [...divisionIds];
