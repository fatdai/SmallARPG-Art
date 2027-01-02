using System;
using System.IO;
using UnityEditor;
using UnityEngine;

// 在独立验证副本的 Assets/Editor 中执行一次。由 Unity 生成可复用的 Sprite 导入元数据。
public static class ImportIronwall
{
    // 沿用现有装备图标的三线性过滤与多级贴图，保留单件透明边缘。
    public static void Run()
    {
        string[] files = Directory.GetFiles("Assets/Game/Art/UI/Ironwall", "item.set.warrior.ironwall.*.png");
        if (files.Length != 8) throw new InvalidDataException("Expected 8 Ironwall icons.");
        foreach (string file in files)
        {
            string path = file.Replace('\\','/');
            var i = (TextureImporter)AssetImporter.GetAtPath(path);
            i.textureType = TextureImporterType.Sprite;
            i.spriteImportMode = SpriteImportMode.Single;
            i.spritePixelsPerUnit = 100f;
            i.spritePivot = new Vector2(.5f, .5f);
            i.alphaSource = TextureImporterAlphaSource.FromInput;
            i.alphaIsTransparency = true;
            i.sRGBTexture = true;
            i.mipmapEnabled = true;
            i.filterMode = FilterMode.Trilinear;
            i.wrapMode = TextureWrapMode.Clamp;
            i.textureCompression = TextureImporterCompression.Uncompressed;
            i.maxTextureSize = 256;
            i.SaveAndReimport();
            var icon = AssetDatabase.LoadAssetAtPath<Sprite>(path);
            if (icon == null || icon.name != Path.GetFileNameWithoutExtension(path) ||
                icon.rect.size != new Vector2(256, 256) || icon.texture.isReadable)
                throw new InvalidOperationException(path);
            Debug.Log("IRONWALL " + icon.name + " " + AssetDatabase.AssetPathToGUID(path));
        }
    }
}
