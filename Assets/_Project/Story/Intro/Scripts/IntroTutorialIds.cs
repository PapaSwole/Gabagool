namespace Gabagool.Story.Intro
{
    public enum IntroStepId
    {
        Greet = 0,
        MoveAndLook = 1,
        Camera = 2,
        Phone = 3,
        Wallet = 4,
        BuyBusiness = 5,
        ServeCustomer = 6,
        Casino = 7,
        Save = 8,
        Done = 9
    }

    public static class IntroTutorialIds
    {
        public const string MentorName = "Uncle Sal Gabagool";
        public const string SaveKey = "story.intro";
        public const string PrefPrefix = "Gabagool.Story.Intro.";
        public const int StepCount = 9;
    }
}
