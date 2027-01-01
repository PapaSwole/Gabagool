#if UNITY_EDITOR
using System;

[Serializable]
public class CityLayout
{
    public string districtId;
    public string displayName;
    public string units;
    public float gridMeters;
    public float cellSizeMeters;
    public float doorWidth;
    public float doorHeight;
    public float sidewalkWidth;
    public float sidewalkHeight;
    public float originLat;
    public float originLon;
    public float south;
    public float west;
    public float north;
    public float east;
    public float minX;
    public float maxX;
    public float minZ;
    public float maxZ;
    public string attribution;
    public string widenHint;
    public string districtSceneName;
    public CityOffset worldOffset;
    public CityFastTravel fastTravel;
    public CityRoad[] roads;
    public CityBuilding[] buildings;
    public CityCell[] cells;
}

[Serializable]
public class CityOffset
{
    public float x;
    public float y;
    public float z;
}

[Serializable]
public class CityCell
{
    public int x;
    public int z;
    public string sceneName;
    public float minX;
    public float maxX;
    public float minZ;
    public float maxZ;
}

[Serializable]
public class CityFastTravel
{
    public string id;
    public string kind;
    public string name;
    public float x;
    public float y;
    public float z;
    public float yawDeg;
}

[Serializable]
public class CityRoad
{
    public string id;
    public string name;
    public string highway;
    public float width;
    public CityPoint[] points;
}

[Serializable]
public class CityPoint
{
    public float x;
    public float z;
}

[Serializable]
public class CityBuilding
{
    public string id;
    public string sourceId;
    public string name;
    public string archetype;
    public int rentTier;
    public int seed;
    public int stories;
    public float height;
    public int lucode;
    public float centerX;
    public float centerZ;
    public float width;
    public float depth;
    public float yawDeg;
    public bool enterable;
    public int cellX;
    public int cellZ;
    public float area;
    public CityPoint[] footprint;
}
#endif
