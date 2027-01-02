using System;
using Unity.Netcode;

namespace Gabagool.Characters
{
    /// <summary>
    /// Compact replicated player look. Late joiners receive the current NetworkVariable value.
    /// NGO 3.3 serializes this through INetworkSerializable.
    /// </summary>
    public struct PlayerLookNet : INetworkSerializable, IEquatable<PlayerLookNet>
    {
        public byte Version;
        public byte Gender;
        public byte BodyType;
        public byte Skin;
        public byte Face;
        public byte HairStyle;
        public byte HairColor;
        public byte FacialHair;
        public byte Top;
        public byte Bottom;
        public byte Shoes;
        public byte Hat;
        public byte Eyewear;
        public byte Accessory;
        public byte TopColor;
        public byte BottomColor;
        public byte ShoeColor;
        public byte Flags;

        public static PlayerLookNet From(PlayerLookData look)
        {
            look.Clamp();
            return new PlayerLookNet
            {
                Version = look.Version,
                Gender = look.Gender,
                BodyType = look.BodyType,
                Skin = look.Skin,
                Face = look.Face,
                HairStyle = look.HairStyle,
                HairColor = look.HairColor,
                FacialHair = look.FacialHair,
                Top = look.Top,
                Bottom = look.Bottom,
                Shoes = look.Shoes,
                Hat = look.Hat,
                Eyewear = look.Eyewear,
                Accessory = look.Accessory,
                TopColor = look.TopColor,
                BottomColor = look.BottomColor,
                ShoeColor = look.ShoeColor,
                Flags = look.Flags
            };
        }

        public PlayerLookData ToLook()
        {
            var look = new PlayerLookData
            {
                Version = Version,
                Gender = Gender,
                BodyType = BodyType,
                Skin = Skin,
                Face = Face,
                HairStyle = HairStyle,
                HairColor = HairColor,
                FacialHair = FacialHair,
                Top = Top,
                Bottom = Bottom,
                Shoes = Shoes,
                Hat = Hat,
                Eyewear = Eyewear,
                Accessory = Accessory,
                TopColor = TopColor,
                BottomColor = BottomColor,
                ShoeColor = ShoeColor,
                Flags = Flags
            };
            look.Clamp();
            return look;
        }

        public void NetworkSerialize<T>(BufferSerializer<T> serializer) where T : IReaderWriter
        {
            serializer.SerializeValue(ref Version);
            serializer.SerializeValue(ref Gender);
            serializer.SerializeValue(ref BodyType);
            serializer.SerializeValue(ref Skin);
            serializer.SerializeValue(ref Face);
            serializer.SerializeValue(ref HairStyle);
            serializer.SerializeValue(ref HairColor);
            serializer.SerializeValue(ref FacialHair);
            serializer.SerializeValue(ref Top);
            serializer.SerializeValue(ref Bottom);
            serializer.SerializeValue(ref Shoes);
            serializer.SerializeValue(ref Hat);
            serializer.SerializeValue(ref Eyewear);
            serializer.SerializeValue(ref Accessory);
            serializer.SerializeValue(ref TopColor);
            serializer.SerializeValue(ref BottomColor);
            serializer.SerializeValue(ref ShoeColor);
            serializer.SerializeValue(ref Flags);
        }

        public bool Equals(PlayerLookNet other)
        {
            return Version == other.Version &&
                   Gender == other.Gender &&
                   BodyType == other.BodyType &&
                   Skin == other.Skin &&
                   Face == other.Face &&
                   HairStyle == other.HairStyle &&
                   HairColor == other.HairColor &&
                   FacialHair == other.FacialHair &&
                   Top == other.Top &&
                   Bottom == other.Bottom &&
                   Shoes == other.Shoes &&
                   Hat == other.Hat &&
                   Eyewear == other.Eyewear &&
                   Accessory == other.Accessory &&
                   TopColor == other.TopColor &&
                   BottomColor == other.BottomColor &&
                   ShoeColor == other.ShoeColor &&
                   Flags == other.Flags;
        }

        public override bool Equals(object obj)
        {
            return obj is PlayerLookNet other && Equals(other);
        }

        public override int GetHashCode()
        {
            unchecked
            {
                int hash = Version;
                hash = (hash * 397) ^ Gender;
                hash = (hash * 397) ^ BodyType;
                hash = (hash * 397) ^ Skin;
                hash = (hash * 397) ^ Face;
                hash = (hash * 397) ^ HairStyle;
                hash = (hash * 397) ^ HairColor;
                hash = (hash * 397) ^ Top;
                hash = (hash * 397) ^ Bottom;
                hash = (hash * 397) ^ Accessory;
                hash = (hash * 397) ^ Flags;
                return hash;
            }
        }
    }
}
