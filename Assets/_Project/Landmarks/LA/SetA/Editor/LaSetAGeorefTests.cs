#if UNITY_EDITOR
using Gabagool.Landmarks.LA.SetA.Editor;
using NUnit.Framework;
using UnityEngine;

namespace Gabagool.Landmarks.LA.SetA.Tests
{
    public class LaSetAGeorefTests
    {
        [Test]
        public void AnchorMapsToOriginAndAxesMatchCoordinatorConvention()
        {
            var frame = new LaSetAGeoref.Frame
            {
                AnchorLat = LaSetAGeoref.FallbackAnchorLat,
                AnchorLon = LaSetAGeoref.FallbackAnchorLon,
                Source = "test"
            };

            Vector3 origin = LaSetAGeoref.LatLonToWorld(frame.AnchorLat, frame.AnchorLon, frame);
            Assert.AreEqual(0f, origin.x, 0.01f);
            Assert.AreEqual(0f, origin.z, 0.01f);

            Vector3 east = LaSetAGeoref.LatLonToWorld(frame.AnchorLat, frame.AnchorLon + 0.001, frame);
            Vector3 north = LaSetAGeoref.LatLonToWorld(frame.AnchorLat + 0.001, frame.AnchorLon, frame);
            Assert.Greater(east.x, 80f);
            Assert.Less(Mathf.Abs(east.z), 0.05f);
            Assert.Greater(north.z, 110f);
            Assert.Less(Mathf.Abs(north.x), 0.05f);
        }

        [Test]
        public void ManifestListsSixLandmarksWithPrefabsAndClearFootprints()
        {
            LaSetAManifest manifest = LaSetAManifestIO.Load();
            Assert.AreEqual(6, manifest.landmarks.Length);
            foreach (LaSetALandmarkRecord rec in manifest.landmarks)
            {
                Assert.IsFalse(string.IsNullOrEmpty(rec.id));
                Assert.IsFalse(string.IsNullOrEmpty(rec.prefab));
                Assert.Greater(rec.height_m, 1f);
                Assert.IsNotNull(rec.clear_footprint_xz);
                Assert.GreaterOrEqual(rec.clear_footprint_xz.Length, 3);
            }
        }
    }
}
#endif
