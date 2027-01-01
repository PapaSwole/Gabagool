namespace Gabagool.Save
{
    /// <summary>
    /// Contract for any host-side system that participates in save/load.
    /// Capture and restore use JSON strings so implementers can rely on
    /// <see cref="UnityEngine.JsonUtility"/> DTOs. Do not put NGO runtime
    /// types, Dictionaries, or third-party JSON tokens in those DTOs.
    /// </summary>
    public interface ISaveable
    {
        /// <summary>
        /// Stable unique key written into the save file (for example
        /// "debug.testSaveable" or "economy.companies").
        /// </summary>
        string SaveKey { get; }

        /// <summary>
        /// Lower values restore first. Use this when one system must exist
        /// before another reads it (companies before businesses).
        /// </summary>
        int RestoreOrder { get; }

        /// <summary>
        /// Snapshot current host state as a JSON object string.
        /// Return "{}" when there is nothing to persist.
        /// </summary>
        string CaptureJson();

        /// <summary>
        /// Apply a previously captured JSON object. Called only on the host
        /// after the listen server is running and the play scene is ready.
        /// </summary>
        void RestoreJson(string json);
    }
}
