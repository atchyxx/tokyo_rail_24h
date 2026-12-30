# 連番画像 → MP4   blender -b --factory-startup -P encode.py -- <画像フォルダー> <出力mp4> <横> <CRF: HIGH|MEDIUM>
import bpy,os,sys
D,OUT,W,Q=sys.argv[-4:];W=int(W);bpy.ops.wm.read_factory_settings();s=bpy.context.scene;fs=sorted(x for x in os.listdir(D) if x.endswith('.jpg'));assert len(fs)==2880,len(fs)
s.render.fps=30;s.sequence_editor_create();st=s.sequence_editor.strips.new_image('f',D+'/'+fs[0],1,1)
for f in fs[1:]:st.elements.append(f)
st.frame_final_duration=len(fs);st.transform.scale_x=st.transform.scale_y=W/1920;s.frame_start=1;s.frame_end=len(fs);r=s.render;r.resolution_x=W;r.resolution_y=W*9//16;r.resolution_percentage=100;s.view_settings.view_transform='Standard'
r.image_settings.media_type='VIDEO';r.image_settings.file_format='FFMPEG';g=r.ffmpeg;g.format='MPEG4';g.codec='H264';g.constant_rate_factor=Q;g.gopsize=60;g.audio_codec='NONE'
r.use_file_extension=False;r.filepath=OUT;bpy.ops.render.render(animation=True)
