using System;
using UnityEditor;

namespace Aether.M02.Editor
{
    /// <summary>
    /// Import settings only. Asset creation and material remapping deliberately run
    /// outside import callbacks, in M02PrefabBuilder.BuildAllAndValidate.
    /// </summary>
    public sealed class M02AssetPostprocessor : AssetPostprocessor
    {
        private const string ModelsRoot = "Assets/AETHER/M02/Models/";

        private void OnPreprocessModel()
        {
            if (!assetPath.StartsWith(ModelsRoot, StringComparison.OrdinalIgnoreCase) ||
                !assetPath.EndsWith(".fbx", StringComparison.OrdinalIgnoreCase))
                return;

            var importer = (ModelImporter)assetImporter;
            importer.importAnimation = false;
            importer.animationType = ModelImporterAnimationType.None;
            importer.importCameras = false;
            importer.importLights = false;
            importer.addCollider = false;

            // The export already bakes world dimensions into the mesh. Keep the FBX
            // unit conversion, authored split normals, and full vertex precision.
            importer.globalScale = 1f;
            importer.useFileScale = true;
            importer.bakeAxisConversion = true;
            importer.importNormals = ModelImporterNormals.Import;
            importer.meshCompression = ModelImporterMeshCompression.Off;

            // Embed temporary source materials on initial import. Never search the
            // project for similarly named materials or create external assets here.
            importer.materialImportMode = ModelImporterMaterialImportMode.ImportStandard;
            importer.materialLocation = ModelImporterMaterialLocation.InPrefab;
        }
    }
}
