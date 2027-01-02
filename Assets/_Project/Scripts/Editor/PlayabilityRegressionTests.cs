#if UNITY_EDITOR
using System;
using UnityEditor;
using UnityEngine;
using Gabagool.Core;
using Gabagool.Economy;
using Gabagool.Player;
#if UNITY_INCLUDE_TESTS
using NUnit.Framework;
#endif

namespace Gabagool.Editor.Tests
{
    /// <summary>
    /// Regression checks for every playability fix:
    /// - GameplayInputGate Escape consumption & panel blocking
    /// - PlayerController coyote time & jump buffer
    /// - PlayerController fall-through-world & city boundary safety
    /// - BusinessInteractor hysteresis
    /// - GameSettings -mute CLI parsing
    /// Callable both via Unity Test Framework (EditMode) and directly via -executeMethod.
    /// </summary>
    public static class PlayabilityRegressionTests
    {
        [MenuItem("Tools/Gabagool/Tests/Run Playability Regression Checks")]
        public static void RunRegressionChecksBatch()
        {
            TestInputGateAndEscapeConsumption();
            TestCoyoteTimeAndJumpBuffer();
            TestFallRecoveryAndCityBoundary();
            TestBusinessFocusHysteresis();
            TestMuteCliFlagParsing();
            Debug.Log("[PlayabilityRegressionTests] ALL 5 REGRESSION CHECKS PASSED.");
        }

#if UNITY_INCLUDE_TESTS
        [Test]
#endif
        public static void TestInputGateAndEscapeConsumption()
        {
            GameplayInputGate.ResetAll();
            AssertTrue(!GameplayInputGate.BlocksGameplayInput, "Gate should start unblocked");

            GameplayInputGate.SetPauseMenuOpen(true);
            AssertTrue(GameplayInputGate.BlocksGameplayInput, "Pause menu must block gameplay input");
            AssertTrue(GameplayInputGate.BlocksMouseLook, "Pause menu must block mouse look");

            GameplayInputGate.ConsumeEscapeThisFrame();
            AssertTrue(GameplayInputGate.EscapeConsumedThisFrame, "Escape should be marked consumed on same frame");

            GameplayInputGate.ResetAll();
            AssertTrue(!GameplayInputGate.BlocksGameplayInput, "ResetAll must unblock input");
        }

#if UNITY_INCLUDE_TESTS
        [Test]
#endif
        public static void TestCoyoteTimeAndJumpBuffer()
        {
            float coyote = 0f;
            float buffer = 0f;

            // Grounded idle charges coyote timer
            bool jumped = PlayerController.EvaluateJump(true, false, 0.016f, 0.12f, 0.12f, ref coyote, ref buffer);
            AssertTrue(!jumped, "Should not jump without press");
            AssertTrue(coyote > 0.1f, "Coyote timer should be charged while grounded");

            // Step off ledge for 0.08s then press jump -> coyote jump succeeds
            jumped = PlayerController.EvaluateJump(false, true, 0.08f, 0.12f, 0.12f, ref coyote, ref buffer);
            AssertTrue(jumped, "Coyote jump within 0.12s after leaving ground must succeed");

            // Pressing jump again mid-air must NOT double-jump
            jumped = PlayerController.EvaluateJump(false, true, 0.016f, 0.12f, 0.12f, ref coyote, ref buffer);
            AssertTrue(!jumped, "Mid-air press must not double-jump");
            AssertTrue(buffer > 0.05f, "Jump buffer should be armed for upcoming landing");

            // Landing within 0.05s triggers buffered jump
            jumped = PlayerController.EvaluateJump(true, false, 0.05f, 0.12f, 0.12f, ref coyote, ref buffer);
            AssertTrue(jumped, "Buffered jump must fire immediately upon landing");
        }

#if UNITY_INCLUDE_TESTS
        [Test]
#endif
        public static void TestFallRecoveryAndCityBoundary()
        {
            AssertTrue(!PlayerController.ShouldRecoverFromFall(0f), "Y=0 must not trigger fall recovery");
            AssertTrue(PlayerController.ShouldRecoverFromFall(-12f), "Y=-12 must trigger fall recovery");

            bool clampedInside = PlayerController.TryClampToCityBoundary(new Vector3(100f, 1f, 200f), 2200f, out Vector3 insideOut);
            AssertTrue(!clampedInside, "Inside city radius must not clamp");

            bool clampedOutside = PlayerController.TryClampToCityBoundary(new Vector3(2500f, 1f, 0f), 2200f, out Vector3 outsideOut);
            AssertTrue(clampedOutside, "Outside city radius must clamp");
            AssertTrue(outsideOut.x < 2200f && outsideOut.x > 2190f, "Clamped position must sit just inside boundary");
        }

#if UNITY_INCLUDE_TESTS
        [Test]
#endif
        public static void TestBusinessFocusHysteresis()
        {
            float[] distances = { 2.5f, 2.3f };
            bool[] inRange = { true, true };

            // Without prior focus, closer business (index 1 at 2.3m) wins
            int pickNoFocus = BusinessInteractor.SelectFocusedIndex(-1, distances, inRange, 0.4f);
            AssertTrue(pickNoFocus == 1, "Closer business should win when no prior focus");

            // With focus on index 0 (2.5m) and 0.4m hysteresis -> effective 2.1m < 2.3m -> keeps index 0 (no flicker!)
            int pickWithFocus = BusinessInteractor.SelectFocusedIndex(0, distances, inRange, 0.4f);
            AssertTrue(pickWithFocus == 0, "Hysteresis must prevent prompt flickering when distances are close");
        }

#if UNITY_INCLUDE_TESTS
        [Test]
#endif
        public static void TestMuteCliFlagParsing()
        {
            AssertTrue(GameSettings.HasCliFlag(new[] { "Gabagool.exe", "-mute", "-direct" }, "-mute"), "Should detect -mute");
            AssertTrue(GameSettings.HasCliFlag(new[] { "Gabagool.exe", "-MUTE" }, "-mute"), "Should be case-insensitive");
            AssertTrue(!GameSettings.HasCliFlag(new[] { "Gabagool.exe", "-direct" }, "-mute"), "Should return false when absent");
        }

        private static void AssertTrue(bool condition, string message)
        {
            if (!condition)
                throw new Exception("[PlayabilityRegressionTests] FAILED: " + message);
        }
    }
}
#endif
