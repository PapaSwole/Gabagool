# Realistic building assets: sources and licenses

All texture sets added for the realistic building pass are CC0 (public domain).
CC0 allows commercial use, modification and redistribution, and does not require
attribution. Credit is given here anyway.

Installed at 2K (JPG color/normal, PNG packed mask). Mask packing for URP:
R = metallic, G = ambient occlusion, B = 0, A = smoothness (1 - roughness).

## ambientCG (CC0) - https://ambientcg.com/list?license=CC0
License: https://docs.ambientcg.com/license/

Photo building facades (windows, frames, wall surfaces):
- Facade001: https://ambientcg.com/view?id=Facade001
- Facade006: https://ambientcg.com/view?id=Facade006
- Facade017: https://ambientcg.com/view?id=Facade017 (includes emission map)
- Facade018A: https://ambientcg.com/view?id=Facade018A
- Facade019A: https://ambientcg.com/view?id=Facade019A
- Facade020A: https://ambientcg.com/view?id=Facade020A
- Facade021A: https://ambientcg.com/view?id=Facade021A
- Facade021B: https://ambientcg.com/view?id=Facade021B (includes emission map)
- Facade022A: https://ambientcg.com/view?id=Facade022A
- Facade023A: https://ambientcg.com/view?id=Facade023A
- Facade024A: https://ambientcg.com/view?id=Facade024A
- Facade025A: https://ambientcg.com/view?id=Facade025A

Surfaces:
- Bricks059: https://ambientcg.com/view?id=Bricks059
- Bricks085: https://ambientcg.com/view?id=Bricks085
- Concrete034: https://ambientcg.com/view?id=Concrete034
- Metal032: https://ambientcg.com/view?id=Metal032
- Plaster001: https://ambientcg.com/view?id=Plaster001
- Gravel022 (roof gravel): https://ambientcg.com/view?id=Gravel022

## Poly Haven (CC0) - https://polyhaven.com/textures
License: https://polyhaven.com/license

- white_stucco: https://polyhaven.com/a/white_stucco
- painted_plaster_wall: https://polyhaven.com/a/painted_plaster_wall
- beige_wall_001: https://polyhaven.com/a/beige_wall_001
- concrete_wall_004: https://polyhaven.com/a/concrete_wall_004

## How they are used

The textures are projected in world space by the shader
"Gabagool/Realistic Facade" (Assets/_Project/Art/Realistic/Shaders), so the
scaled box walls of the Vegas buildings get correctly sized windows without UV work.
Materials are in Assets/_Project/Art/Realistic/Materials and are listed in
Assets/_Project/Art/Realistic/Resources/RealisticFacadeLibrary.asset.
Rebuild them with the menu Gabagool > Art > Build Realistic Facade Materials.
