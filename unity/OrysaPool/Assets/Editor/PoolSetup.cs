using System;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

public static class PoolSetup
{
    const string Path = "Assets/Pool.unity";

    [MenuItem("Orysa/Prepare Pool")]
    public static void Prepare()
    {
        if(!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
        if(AssetDatabase.LoadAssetAtPath<SceneAsset>(Path)==null)
        {
            var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            var room=new GameObject("Orysa Pool").AddComponent<PoolRoom>();
            const string surface="Assets/PoolSurface.mat";
            room.finish=AssetDatabase.LoadAssetAtPath<Material>(surface);
            if(!room.finish)
            {
                room.finish=new Material(Shader.Find("Standard"));
                AssetDatabase.CreateAsset(room.finish,surface);
            }
            if(!EditorSceneManager.SaveScene(scene,Path)) throw new Exception("Cannot save pool scene");
        }
        else EditorSceneManager.OpenScene(Path);
        EditorBuildSettings.scenes=new[]{new EditorBuildSettingsScene(Path,true)};
        Check();
    }

    // Unity Build Automation: Advanced settings > Pre-export method.
    public static void BeforeExport()
    {
        Prepare();
        if(!AssetDatabase.LoadAssetAtPath<SceneAsset>(Path) ||
           EditorBuildSettings.scenes.Length!=1 ||
           EditorBuildSettings.scenes[0].path!=Path ||
           !EditorBuildSettings.scenes[0].enabled)
            throw new Exception("Pool scene is missing from build settings");
        AssetDatabase.SaveAssets();
    }

    // Local batch-mode build with the WebGL module installed.
    public static void BuildWeb()
    {
        if(EditorUserBuildSettings.activeBuildTarget!=BuildTarget.WebGL)
            throw new Exception("Start Unity with -buildTarget WebGL");
        BeforeExport();
        var report=BuildPipeline.BuildPlayer(new[]{Path}, "Build/Web", BuildTarget.WebGL, BuildOptions.None);
        if(report.summary.result!=UnityEditor.Build.Reporting.BuildResult.Succeeded)
            throw new Exception("Pool build failed: "+report.summary.result);
    }

    [MenuItem("Orysa/Check physics")]
    public static void Check()
    {
        int count=0;
        foreach(var line in System.IO.File.ReadAllLines("Assets/Editor/Breaks.csv"))
        {
            var fields=line.Split(',');
            var t=new QuickTable();
            if(!t.Shoot(int.Parse(fields[0]),int.Parse(fields[1]),int.Parse(fields[2]),int.Parse(fields[3])))
                throw new Exception("Shot rejected");
            while(t.moving) t.Step();
            for(int i=0;i<8;i++)
            {
                if(Math.Round(t.x[i]*1000)!=int.Parse(fields[4+i*2]) ||
                   Math.Round(t.y[i]*1000)!=int.Parse(fields[5+i*2]))
                    throw new Exception($"Case {count}, ball {i} diverged");
            }
            if(t.score[0]!=int.Parse(fields[20]) || t.score[1]!=int.Parse(fields[21]) ||
               t.turn!=int.Parse(fields[22])) throw new Exception($"Case {count} scoring mismatch");
            count++;
        }
        if(count!=48) throw new Exception("Expected 48 server cases");
        Debug.Log($"Pool server checks passed: {count}");
    }
}
