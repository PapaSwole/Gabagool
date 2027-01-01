namespace Gabagool.Save
{
    /// <summary>
    /// One step in the save-format migration chain. Implement and register
    /// additional migrators when <see cref="SaveFormat.CurrentVersion"/> increases.
    /// </summary>
    public interface ISaveMigrator
    {
        int FromVersion { get; }
        int ToVersion { get; }
        void Migrate(SaveFileDto saveFile);
    }
}
