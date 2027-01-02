using UnityEngine;

namespace Gabagool.Characters
{
    /// <summary>
    /// Drives blink, look, mouth, and expression weights when a mesh actually has blendshapes.
    /// Quaternius crowd meshes currently have none; this stays ready for later heads.
    /// </summary>
    public sealed class FaceBlendshapeDriver
    {
        private SkinnedMeshRenderer[] _renderers = System.Array.Empty<SkinnedMeshRenderer>();
        private int[][] _blink;
        private int[][] _lookX;
        private int[][] _lookY;
        private int[][] _jaw;
        private int[][] _smile;
        private int[][] _frown;
        private int[][] _browUp;
        private int[][] _browDown;
        private int[][] _wide;
        public bool HasAny { get; private set; }

        public void Bind(GameObject visual)
        {
            HasAny = false;
            if (visual == null)
            {
                _renderers = System.Array.Empty<SkinnedMeshRenderer>();
                return;
            }

            _renderers = visual.GetComponentsInChildren<SkinnedMeshRenderer>(true);
            int n = _renderers.Length;
            _blink = new int[n][];
            _lookX = new int[n][];
            _lookY = new int[n][];
            _jaw = new int[n][];
            _smile = new int[n][];
            _frown = new int[n][];
            _browUp = new int[n][];
            _browDown = new int[n][];
            _wide = new int[n][];

            for (int r = 0; r < n; r++)
            {
                Mesh mesh = _renderers[r] != null ? _renderers[r].sharedMesh : null;
                if (mesh == null || mesh.blendShapeCount <= 0)
                {
                    _blink[r] = System.Array.Empty<int>();
                    _lookX[r] = System.Array.Empty<int>();
                    _lookY[r] = System.Array.Empty<int>();
                    _jaw[r] = System.Array.Empty<int>();
                    _smile[r] = System.Array.Empty<int>();
                    _frown[r] = System.Array.Empty<int>();
                    _browUp[r] = System.Array.Empty<int>();
                    _browDown[r] = System.Array.Empty<int>();
                    _wide[r] = System.Array.Empty<int>();
                    continue;
                }

                _blink[r] = Match(mesh, "blink", "eyeblink", "eyesclosed", "eye_close", "vrc.blink");
                _lookX[r] = Match(mesh, "lookleft", "lookright", "eyelook", "eye_look");
                _lookY[r] = Match(mesh, "lookup", "lookdown", "eyelookup", "eyelookdown");
                _jaw[r] = Match(mesh, "jawopen", "mouthopen", "viseme_aa", "vrc.v_aa", "jaw_open");
                _smile[r] = Match(mesh, "smile", "mouthsmile", "mouth_smile");
                _frown[r] = Match(mesh, "frown", "mouthfrown", "mouth_frown");
                _browUp[r] = Match(mesh, "browup", "browinnerup", "browouterup", "surprised");
                _browDown[r] = Match(mesh, "browdown", "angry", "brow_down");
                _wide[r] = Match(mesh, "eyewide", "eyeswide", "surprise");

                if (_blink[r].Length + _jaw[r].Length + _smile[r].Length + _browUp[r].Length > 0)
                    HasAny = true;
            }
        }

        public void Apply(float blink, float lookX, float lookY, float jaw, FaceExpression expression, float expressionWeight)
        {
            if (!HasAny)
                return;

            float smile = 0f;
            float frown = 0f;
            float browUp = 0f;
            float browDown = 0f;
            float wide = 0f;
            float extraJaw = 0f;
            switch (expression)
            {
                case FaceExpression.Happy:
                    smile = 70f;
                    browUp = 18f;
                    break;
                case FaceExpression.Angry:
                    frown = 45f;
                    browDown = 80f;
                    break;
                case FaceExpression.Surprised:
                    browUp = 90f;
                    wide = 80f;
                    extraJaw = 35f;
                    break;
                case FaceExpression.Sad:
                    frown = 70f;
                    browUp = 35f;
                    break;
                case FaceExpression.Smug:
                    smile = 40f;
                    browUp = 25f;
                    break;
                case FaceExpression.WinningBig:
                    smile = 100f;
                    browUp = 55f;
                    extraJaw = 20f;
                    break;
            }

            smile *= expressionWeight;
            frown *= expressionWeight;
            browUp *= expressionWeight;
            browDown *= expressionWeight;
            wide *= expressionWeight;
            extraJaw *= expressionWeight;

            for (int r = 0; r < _renderers.Length; r++)
            {
                SkinnedMeshRenderer smr = _renderers[r];
                if (smr == null)
                    continue;
                Set(smr, _blink[r], blink * 100f);
                Set(smr, _lookX[r], Mathf.Abs(lookX) * 70f);
                Set(smr, _lookY[r], Mathf.Abs(lookY) * 70f);
                Set(smr, _jaw[r], Mathf.Clamp01(jaw + extraJaw / 100f) * 100f);
                Set(smr, _smile[r], smile);
                Set(smr, _frown[r], frown);
                Set(smr, _browUp[r], browUp);
                Set(smr, _browDown[r], browDown);
                Set(smr, _wide[r], wide);
            }
        }

        public void ResetWeights()
        {
            Apply(0f, 0f, 0f, 0f, FaceExpression.Neutral, 0f);
        }

        private static void Set(SkinnedMeshRenderer smr, int[] indices, float weight)
        {
            if (indices == null)
                return;
            float w = Mathf.Clamp(weight, 0f, 100f);
            for (int i = 0; i < indices.Length; i++)
                smr.SetBlendShapeWeight(indices[i], w);
        }

        private static int[] Match(Mesh mesh, params string[] tokens)
        {
            var found = new System.Collections.Generic.List<int>(4);
            int count = mesh.blendShapeCount;
            for (int i = 0; i < count; i++)
            {
                string name = mesh.GetBlendShapeName(i);
                if (string.IsNullOrEmpty(name))
                    continue;
                string lower = name.ToLowerInvariant();
                for (int t = 0; t < tokens.Length; t++)
                {
                    if (lower.IndexOf(tokens[t], System.StringComparison.Ordinal) >= 0)
                    {
                        found.Add(i);
                        break;
                    }
                }
            }
            return found.ToArray();
        }
    }
}
