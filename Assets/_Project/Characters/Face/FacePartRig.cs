using UnityEngine;

namespace Gabagool.Characters
{
    /// <summary>
    /// Binds eyes, lids, brows, and mouth objects and poses them procedurally.
    /// </summary>
    public sealed class FacePartRig
    {
        private Transform _eyeL;
        private Transform _eyeR;
        private Transform _irisL;
        private Transform _irisR;
        private Transform _pupilL;
        private Transform _pupilR;
        private Transform _lidL;
        private Transform _lidR;
        private Transform _browL;
        private Transform _browR;
        private Transform _mouth;
        private Transform _lip;
        private Pose _eyeL0, _eyeR0, _irisL0, _irisR0, _pupilL0, _pupilR0;
        private Pose _lidL0, _lidR0, _browL0, _browR0, _mouth0, _lip0;
        public bool HasParts { get; private set; }

        private struct Pose
        {
            public Vector3 Position;
            public Quaternion Rotation;
            public Vector3 Scale;
            public bool Valid;
        }

        public void Bind(Transform visualRoot, Transform head)
        {
            Restore();
            Transform search = visualRoot != null ? visualRoot : head;
            _eyeL = Find(search, "PD_EyeL", "FA_EyeL", "EyeL", "LeftEye", "Eye_L");
            _eyeR = Find(search, "PD_EyeR", "FA_EyeR", "EyeR", "RightEye", "Eye_R");
            _irisL = Find(search, "PD_EyeLIris", "FA_EyeLIris", "EyeLIris", "IrisL");
            _irisR = Find(search, "PD_EyeRIris", "FA_EyeRIris", "EyeRIris", "IrisR");
            _pupilL = Find(search, "PD_EyeLPupil", "FA_EyeLPupil", "EyeLPupil", "PupilL");
            _pupilR = Find(search, "PD_EyeRPupil", "FA_EyeRPupil", "EyeRPupil", "PupilR");
            _lidL = Find(search, "FA_LidL", "LidL", "EyelidL");
            _lidR = Find(search, "FA_LidR", "LidR", "EyelidR");
            _browL = Find(search, "PD_BrowL", "FA_BrowL", "BrowL", "EyebrowL", "LeftBrow");
            _browR = Find(search, "PD_BrowR", "FA_BrowR", "BrowR", "EyebrowR", "RightBrow");
            _mouth = Find(search, "PD_Mouth", "FA_Mouth", "Mouth");
            _lip = Find(search, "PD_Lip", "FA_Lip", "Lip", "LowerLip");

            _eyeL0 = Capture(_eyeL);
            _eyeR0 = Capture(_eyeR);
            _irisL0 = Capture(_irisL);
            _irisR0 = Capture(_irisR);
            _pupilL0 = Capture(_pupilL);
            _pupilR0 = Capture(_pupilR);
            _lidL0 = Capture(_lidL);
            _lidR0 = Capture(_lidR);
            _browL0 = Capture(_browL);
            _browR0 = Capture(_browR);
            _mouth0 = Capture(_mouth);
            _lip0 = Capture(_lip);
            HasParts = _eyeL0.Valid || _browL0.Valid || _mouth0.Valid || _lidL0.Valid;
        }

        public void Apply(float blink, float lookX, float lookY, float jaw, FaceExpression expression, float expressionWeight)
        {
            if (!HasParts)
                return;

            float browLift = 0f;
            float browDrop = 0f;
            float browTilt = 0f;
            float mouthWide = 1f;
            float mouthLift = 0f;
            float mouthOpen = jaw;
            float smirk = 0f;
            float lidBias = 0f;

            switch (expression)
            {
                case FaceExpression.Happy:
                    browLift = 0.006f;
                    mouthWide = 1.18f;
                    mouthLift = 0.004f;
                    break;
                case FaceExpression.Angry:
                    browDrop = 0.008f;
                    browTilt = 14f;
                    mouthWide = 0.92f;
                    mouthLift = -0.003f;
                    lidBias = 0.18f;
                    break;
                case FaceExpression.Surprised:
                    browLift = 0.014f;
                    mouthOpen = Mathf.Max(mouthOpen, 0.55f);
                    mouthWide = 0.82f;
                    break;
                case FaceExpression.Sad:
                    browLift = 0.004f;
                    browTilt = -12f;
                    mouthWide = 0.90f;
                    mouthLift = -0.005f;
                    break;
                case FaceExpression.Smug:
                    browLift = 0.008f;
                    smirk = 0.006f;
                    mouthWide = 1.08f;
                    mouthLift = 0.002f;
                    break;
                case FaceExpression.WinningBig:
                    browLift = 0.012f;
                    mouthWide = 1.28f;
                    mouthLift = 0.006f;
                    mouthOpen = Mathf.Max(mouthOpen, 0.28f);
                    lidBias = 0.12f;
                    break;
            }

            browLift *= expressionWeight;
            browDrop *= expressionWeight;
            browTilt *= expressionWeight;
            mouthWide = Mathf.Lerp(1f, mouthWide, expressionWeight);
            mouthLift *= expressionWeight;
            smirk *= expressionWeight;
            lidBias *= expressionWeight;
            if (expression == FaceExpression.Surprised)
                mouthOpen = Mathf.Lerp(jaw, mouthOpen, expressionWeight);

            float closed = Mathf.Clamp01(Mathf.Max(blink, lidBias));
            ApplyEye(_eyeL, _eyeL0, closed);
            ApplyEye(_eyeR, _eyeR0, closed);
            ApplyLook(_irisL, _irisL0, lookX, lookY, 0.010f);
            ApplyLook(_irisR, _irisR0, lookX, lookY, 0.010f);
            ApplyLook(_pupilL, _pupilL0, lookX, lookY, 0.012f);
            ApplyLook(_pupilR, _pupilR0, lookX, lookY, 0.012f);
            ApplyLid(_lidL, _lidL0, closed);
            ApplyLid(_lidR, _lidR0, closed);
            ApplyBrow(_browL, _browL0, browLift - browDrop, browTilt, true);
            ApplyBrow(_browR, _browR0, browLift - browDrop, -browTilt, false);
            ApplyMouth(_mouth, _mouth0, mouthWide, mouthLift, mouthOpen, smirk);
            ApplyMouth(_lip, _lip0, mouthWide * 0.96f, mouthLift - mouthOpen * 0.008f, mouthOpen * 0.6f, smirk);
        }

        public void Restore()
        {
            RestorePart(_eyeL, _eyeL0);
            RestorePart(_eyeR, _eyeR0);
            RestorePart(_irisL, _irisL0);
            RestorePart(_irisR, _irisR0);
            RestorePart(_pupilL, _pupilL0);
            RestorePart(_pupilR, _pupilR0);
            RestorePart(_lidL, _lidL0);
            RestorePart(_lidR, _lidR0);
            RestorePart(_browL, _browL0);
            RestorePart(_browR, _browR0);
            RestorePart(_mouth, _mouth0);
            RestorePart(_lip, _lip0);
        }

        private static Transform Find(Transform root, params string[] names)
        {
            if (root == null)
                return null;
            for (int i = 0; i < names.Length; i++)
            {
                Transform found = FaceMeshUtil.FindNamed(root, names[i]);
                if (found != null)
                    return found;
            }
            return null;
        }

        private static Pose Capture(Transform t)
        {
            if (t == null)
                return default;
            return new Pose
            {
                Position = t.localPosition,
                Rotation = t.localRotation,
                Scale = t.localScale,
                Valid = true
            };
        }

        private static void RestorePart(Transform t, Pose pose)
        {
            if (t == null || !pose.Valid)
                return;
            t.localPosition = pose.Position;
            t.localRotation = pose.Rotation;
            t.localScale = pose.Scale;
        }

        private static void ApplyEye(Transform eye, Pose pose, float closed)
        {
            if (eye == null || !pose.Valid)
                return;
            Vector3 scale = pose.Scale;
            scale.y = pose.Scale.y * Mathf.Lerp(1f, 0.08f, closed);
            eye.localScale = scale;
        }

        private static void ApplyLook(Transform part, Pose pose, float lookX, float lookY, float amount)
        {
            if (part == null || !pose.Valid)
                return;
            part.localPosition = pose.Position + new Vector3(lookX * amount, lookY * amount, 0f);
        }

        private static void ApplyLid(Transform lid, Pose pose, float closed)
        {
            if (lid == null || !pose.Valid)
                return;
            lid.localPosition = pose.Position + new Vector3(0f, Mathf.Lerp(0.012f, -0.004f, closed), 0f);
            Vector3 scale = pose.Scale;
            scale.y = pose.Scale.y * Mathf.Lerp(0.18f, 1.15f, closed);
            lid.localScale = scale;
        }

        private static void ApplyBrow(Transform brow, Pose pose, float lift, float tilt, bool left)
        {
            if (brow == null || !pose.Valid)
                return;
            brow.localPosition = pose.Position + new Vector3(left ? -Mathf.Abs(tilt) * 0.00015f : Mathf.Abs(tilt) * 0.00015f, lift, 0f);
            brow.localRotation = pose.Rotation * Quaternion.Euler(0f, 0f, tilt);
        }

        private static void ApplyMouth(Transform mouth, Pose pose, float wide, float lift, float open, float smirk)
        {
            if (mouth == null || !pose.Valid)
                return;
            mouth.localPosition = pose.Position + new Vector3(smirk, lift, 0f);
            Vector3 scale = pose.Scale;
            scale.x = pose.Scale.x * wide;
            scale.y = pose.Scale.y * (1f + open * 2.4f);
            mouth.localScale = scale;
        }
    }
}
