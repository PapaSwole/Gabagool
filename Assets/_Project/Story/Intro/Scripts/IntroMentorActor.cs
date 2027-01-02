using UnityEngine;
using Gabagool.Characters;

namespace Gabagool.Story.Intro
{
    /// <summary>
    /// Local-only Uncle Sal. Not a NetworkObject, so each client can greet
    /// their own player without touching replicated world state.
    /// </summary>
    public sealed class IntroMentorActor : MonoBehaviour
    {
        public const float WalkSpeed = 2.4f;
        public const float FollowDistance = 2.6f;

        private CharacterVisualHost _host;
        private Transform _follow;
        private Vector3 _anchor;
        private bool _built;
        private bool _usedFallback;

        public Vector3 MarkerPosition => transform.position + Vector3.up * 2.15f;

        public static IntroMentorActor Spawn(Vector3 nearPlayer, Vector3 plaza)
        {
            var go = new GameObject("UncleSalGabagool");
            var actor = go.AddComponent<IntroMentorActor>();
            Vector3 spawn = nearPlayer + new Vector3(2.4f, 0f, 1.6f);
            if ((plaza - Vector3.zero).sqrMagnitude > 1f)
            {
                Vector3 towardPlaza = plaza - nearPlayer;
                towardPlaza.y = 0f;
                if (towardPlaza.sqrMagnitude > 0.25f)
                    spawn = nearPlayer + towardPlaza.normalized * 3.2f;
            }

            spawn.y = SampleGround(spawn, nearPlayer.y);
            go.transform.position = spawn;
            actor._anchor = spawn;
            actor.BuildLook();
            actor.BuildNameplate();
            return actor;
        }

        public void Follow(Transform player)
        {
            _follow = player;
        }

        public void SnapNear(Vector3 playerPos)
        {
            Vector3 pos = playerPos + new Vector3(2.2f, 0f, 1.4f);
            pos.y = SampleGround(pos, playerPos.y);
            transform.position = pos;
        }

        private void Update()
        {
            if (!_built || _usedFallback)
                BuildLook();

            Vector3 target = _anchor;
            if (_follow != null)
            {
                Vector3 away = transform.position - _follow.position;
                away.y = 0f;
                if (away.sqrMagnitude < 0.04f)
                    away = -_follow.forward;
                away.Normalize();
                target = _follow.position + away * FollowDistance;
                target.y = SampleGround(target, _follow.position.y);

                Vector3 look = _follow.position - transform.position;
                look.y = 0f;
                if (look.sqrMagnitude > 0.01f)
                    transform.rotation = Quaternion.Slerp(transform.rotation, Quaternion.LookRotation(look), Time.deltaTime * 4f);
            }

            Vector3 next = Vector3.MoveTowards(transform.position, target, WalkSpeed * Time.deltaTime);
            next.y = SampleGround(next, transform.position.y);
            transform.position = next;
        }

        private void BuildLook()
        {
            CharacterCatalog catalog = CharacterCatalog.Load();
            _host = GetComponent<CharacterVisualHost>();
            if (_host == null)
                _host = gameObject.AddComponent<CharacterVisualHost>();

            if (catalog != null)
            {
                CharacterAppearance look = IntroMentorLook.Build();
                IntroMentorLook.ApplyCatalogFallbacks(look, catalog);
                _host.Apply(look, catalog);
                if (_host.VisualRoot != null)
                {
                    IntroMentorLook.AttachSignatureProps(_host.VisualRoot.transform);
                    Transform fallback = transform.Find("FallbackBody");
                    if (fallback != null)
                        fallback.gameObject.SetActive(false);
                    Transform fallbackHead = transform.Find("FallbackHead");
                    if (fallbackHead != null)
                        fallbackHead.gameObject.SetActive(false);
                    _built = true;
                    _usedFallback = false;
                    return;
                }
            }

            if (!_built)
            {
                IntroMentorLook.DressFallbackCapsule(transform);
                IntroMentorLook.AttachSignatureProps(transform);
                _built = true;
                _usedFallback = true;
            }
        }

        private void BuildNameplate()
        {
            if (transform.Find("Nameplate") != null)
                return;

            var plate = new GameObject("Nameplate");
            plate.transform.SetParent(transform, false);
            plate.transform.localPosition = new Vector3(0f, 2.15f, 0f);
            var text = plate.AddComponent<TextMesh>();
            text.text = IntroTutorialIds.MentorName;
            text.fontSize = 48;
            text.characterSize = 0.045f;
            text.anchor = TextAnchor.MiddleCenter;
            text.alignment = TextAlignment.Center;
            text.color = new Color(0.95f, 0.82f, 0.32f);
            plate.AddComponent<IntroBillboard>();
        }

        public static float SampleGround(Vector3 position, float fallbackY)
        {
            RaycastHit hit;
            if (Physics.Raycast(position + Vector3.up * 3f, Vector3.down, out hit, 10f))
                return hit.point.y;
            return fallbackY;
        }
    }

    public sealed class IntroBillboard : MonoBehaviour
    {
        private void LateUpdate()
        {
            Camera cam = Camera.main;
            if (cam == null)
                return;
            transform.rotation = Quaternion.LookRotation(transform.position - cam.transform.position);
        }
    }
}
