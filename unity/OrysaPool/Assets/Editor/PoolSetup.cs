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
        if(!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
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
        if(count<1) throw new Exception("Empty suite");
        Debug.Log($"Pool server checks passed: {count}");
    }
}
