const grade = ["国家级","省级","市级","县级"];
const options = values => values.map(value => [value,value]);
export const scope = {
  projects: {
    endpoint: "/api/projects", id: "project_id", name: "project_name", label: "项目", link: "/ui/projects/",
    headings: [["project_code","项目编号","code"],["project_name","项目名称","name"],["region_name","所属地区"],
               ["category","类别"],["level","级别","badge"],["work_count","作品"]],
    filters: [{key:"q",label:"搜索项目",placeholder:"项目名称或编号",limit:100},
              {key:"region_id",label:"地区",source:"regions"}, {key:"category",label:"类别",source:"categories"},
              {key:"level",label:"级别",options:options(grade)}],
    fields: [{key:"project_name",label:"项目名称",required:true,limit:120},
             {key:"region_id",label:"所属地区",required:true,source:"regions",integer:true},
             {key:"category",label:"非遗类别",required:true,limit:60},
             {key:"level",label:"项目级别",required:true,options:options(grade)},
             {key:"description",label:"项目简介",area:true,limit:1500}],
  },
  inheritors: {
    endpoint: "/api/inheritors", id: "inheritor_id", name: "full_name", label: "传承人",
    headings: [["full_name","传承人姓名","name"],["inheritor_level","传承等级","badge"],
               ["organization","所属机构"],["project_names","参与项目"],["biography","个人简介"]],
    filters: [{key:"q",label:"搜索传承人",placeholder:"姓名或机构",limit:100},
              {key:"level",label:"传承等级",options:options(["未定级",...grade])}],
    fields: [{key:"full_name",label:"传承人姓名",required:true,limit:100},
             {key:"inheritor_level",label:"传承等级",options:options(["未定级",...grade]),required:true,default:"未定级"},
             {key:"organization",label:"所属机构",limit:160},{key:"biography",label:"个人简介",area:true,limit:1500}],
  },
  techniques: {
    endpoint: "/api/techniques", id: "technique_id", name: "technique_name", label: "技艺",
    headings: [["technique_name","技艺名称","name"],["project_name","所属项目"],
               ["materials","材料"],["description","工艺说明"],["process_steps","制作步骤"]],
    filters: [{key:"q",label:"搜索技艺",placeholder:"技艺名称或材料",limit:100},
              {key:"project_id",label:"所属项目",source:"projects"}],
    fields: [{key:"technique_name",label:"技艺名称",required:true,limit:120},
             {key:"project_id",label:"所属项目",required:true,source:"projects",integer:true},
             {key:"materials",label:"材料",area:true,limit:1200},
             {key:"description",label:"工艺说明",area:true,limit:1500},
             {key:"process_steps",label:"制作步骤",area:true,limit:2000}],
  },
};
