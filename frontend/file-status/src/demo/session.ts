/**
 * The demonstration session: who the visitor is, and the two personas.
 *
 * The published File is a demonstration, not a client of the operational API. It
 * therefore has no login, no token and no server session: this module is the
 * whole identity layer. It holds the synthetic principal the screens read, and
 * the local switch between the two application experiences the File carries — the
 * founder shell and the client portal.
 *
 * Nothing here leaves the page. There is no network in this File at all; the
 * client the screens call is `../api/client`, which answers from
 * `./fixtures` in memory.
 *
 * Reloading the page returns to the founder persona and the initial fixtures.
 */
import type { Principal } from '../api/types';

export type DemoPersona = 'founder' | 'portal';

/** The synthetic client the portal persona is bound to. */
export const DEMO_PORTAL_CLIENT_ID = 'demo-client-waha';

export interface DemoPersonaSpec {
  id: DemoPersona;
  /** Shown on the switch. */
  label: string;
  /** One line for the switch's tooltip: what this persona demonstrates. */
  description: string;
  principal: Principal;
}

export const DEMO_PERSONAS: DemoPersonaSpec[] = [
  {
    id: 'founder',
    label: 'المؤسس',
    description: 'لوحة المؤسس: 16 تاب، نظرة الشركة والموافقات والتقارير والمستندات وسير العمل.',
    principal: {
      user_id: 'demo-user-founder',
      email: 'founder@demo.invalid',
      display_name: 'مؤسس تجريبي',
      user_type: 'founder',
      tenant_id: null,
      corporate_scope: true,
      auth_provider: 'demo',
      permissions: ['demo.read', 'demo.simulate'],
    },
  },
  {
    id: 'portal',
    label: 'بوابة العميل',
    description: 'بوابة العميل: 9 تابات لعميل واحد اصطناعي، مستنداته وتقاريره وتذاكره.',
    principal: {
      user_id: 'demo-user-portal',
      email: 'portal@demo.invalid',
      display_name: 'مسؤول حساب تجريبي',
      user_type: 'client_user',
      tenant_id: DEMO_PORTAL_CLIENT_ID,
      corporate_scope: false,
      auth_provider: 'demo',
      permissions: ['demo.read', 'demo.simulate'],
    },
  },
];

let persona: DemoPersona = 'founder';
let signedIn = true;

export function getPersona(): DemoPersona {
  return persona;
}

export function personaSpec(id: DemoPersona): DemoPersonaSpec {
  const found = DEMO_PERSONAS.find((item) => item.id === id);
  if (!found) throw new Error(`unknown demonstration persona: ${id}`);
  return found;
}

/** The synthetic principal the screens read. Never a real account. */
export function demoPrincipal(): Principal {
  return personaSpec(persona).principal;
}

/** The demonstration starts signed in: no login screen, no credentials. */
export function demoSessionActive(): boolean {
  return signedIn;
}

export function startDemoSession(): void {
  signedIn = true;
}

export function endDemoSession(): void {
  signedIn = false;
}

export function setPersona(next: DemoPersona): void {
  persona = next;
  signedIn = true;
}

const listeners = new Set<() => void>();

/** Re-render whatever shows the persona, so a switch is never stale. */
export function subscribePersona(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export function notifyPersona(): void {
  listeners.forEach((listener) => listener());
}
