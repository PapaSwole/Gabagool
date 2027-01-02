using UnityEngine;

namespace Gabagool.Interiors.LA
{
    /// <summary>
    /// Marks a staff or patron stand. The point itself has no collider so it
    /// cannot block a doorway even if a later edit nudges it.
    /// </summary>
    [DisallowMultipleComponent]
    public class LAInteriorStaffPoint : MonoBehaviour
    {
        public LAInteriorStaffRole role = LAInteriorStaffRole.Clerk;
        public int seedSalt;
        public bool spawnBody = true;
        public bool faceIntoRoom = true;
        [Tooltip("Optional look target. Empty uses the nearest counter-facing direction.")]
        public Transform lookTarget;

        public Vector3 StandPosition => transform.position;
        public Quaternion StandRotation => transform.rotation;

        private void OnDrawGizmos()
        {
            Gizmos.color = ColorFor(role);
            Vector3 p = transform.position + Vector3.up * 0.05f;
            Gizmos.DrawWireSphere(p, 0.22f);
            Gizmos.DrawLine(p, p + transform.forward * 0.55f);
            Gizmos.DrawWireCube(transform.position + Vector3.up * 0.9f, new Vector3(0.45f, 1.8f, 0.45f));
        }

        public static Color ColorFor(LAInteriorStaffRole role)
        {
            switch (role)
            {
                case LAInteriorStaffRole.Teller: return new Color(0.25f, 0.55f, 0.95f);
                case LAInteriorStaffRole.Bartender: return new Color(0.85f, 0.45f, 0.15f);
                case LAInteriorStaffRole.DJ: return new Color(0.85f, 0.2f, 0.75f);
                case LAInteriorStaffRole.Cook: return new Color(0.95f, 0.85f, 0.25f);
                case LAInteriorStaffRole.Cashier: return new Color(0.2f, 0.8f, 0.45f);
                case LAInteriorStaffRole.Clerk: return new Color(0.45f, 0.75f, 0.85f);
                case LAInteriorStaffRole.Guard: return new Color(0.75f, 0.2f, 0.2f);
                case LAInteriorStaffRole.Worker: return new Color(0.7f, 0.7f, 0.35f);
                case LAInteriorStaffRole.Dealer: return new Color(0.15f, 0.55f, 0.28f);
                case LAInteriorStaffRole.PitBoss: return new Color(0.55f, 0.18f, 0.18f);
                case LAInteriorStaffRole.CageCashier: return new Color(0.85f, 0.72f, 0.22f);
                case LAInteriorStaffRole.Showgirl: return new Color(0.95f, 0.45f, 0.75f);
                case LAInteriorStaffRole.Performer: return new Color(0.75f, 0.35f, 0.9f);
                case LAInteriorStaffRole.Officiant: return new Color(0.9f, 0.9f, 0.85f);
                case LAInteriorStaffRole.PawnBroker: return new Color(0.55f, 0.4f, 0.22f);
                case LAInteriorStaffRole.BuffetAttendant: return new Color(0.95f, 0.7f, 0.3f);
                default: return new Color(0.75f, 0.75f, 0.8f);
            }
        }
    }
}
