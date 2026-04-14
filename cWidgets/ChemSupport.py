import re

from rdkit import Chem
from rdkit.Chem import  Draw,RWMol

from PIL.ImageQt import ImageQt  # 仍然可用，与PySide6兼容
from typing import TYPE_CHECKING
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import QMessageBox
from .cExecption import LackOfRError,EmptyPaddingError,Log, UncertainDockError,Smiles2MolError
if TYPE_CHECKING:
    from .Graphics import NodeItem
    from rdkit.Chem import Bond,Atom,Mol


    

class ChemOperator:
    """
    
    """
    Core_Size=(400,300)
    Normal_In_Table=(300,300)
    Fragment_In_Table=(100,100)

    Quote=re.compile(r'\[[^@\]]+?\]')

    max_index=10000
    @staticmethod
    def StandardizeCore(Core:str)->tuple[str,dict[str,int]]:#处理母核，返回处理后的字符以及映射表
        
        all_signal=ChemOperator.Quote.findall(Core)
        if len(all_signal)==1 and all_signal[0]!="[R1]":
            # if all_signal[0]!='[*]' and all_signal[0]!='[R]':
            #     QMessageBox.warning(None,"Not good site",f"You should use [*] or [R] instead of {all_signal[0]}")
            Core=Core.replace(all_signal[0],'[*]')
            return Core,{all_signal[0]:0,"Max_Index":1}
        if (has_star:=('*' in Core))  and  len(all_signal)>1:#Core多核心中的输入不应该有*
            raise ValueError(f"There is * in {Core}")
        elif has_star:
            return Core,{} 
        
        mapping={}
        all_signal.sort(key=lambda x:int(x[2:len(x)-1]) if len(x)>3 and x!="[F,Cl,Br,I]" else 0)
        Global_Index=0
        if len(set(all_signal))>10000:#impossible
            raise ValueError("This code can't deal with more than 1,0000 site")
        #写死，但方便改
        for signal in all_signal:
            if "F,Cl,Br,I" in signal:
                Core=Core.replace(signal,f"[*:{ChemOperator.max_index}]")
                mapping["X"]=ChemOperator.max_index
                
                continue
            result_index=mapping.setdefault(signal[1:len(signal)-1],None)
            if result_index is None:#代表未处理
                if "R" in signal:
                    Global_Index+=1
                    mapping[signal[1:len(signal)-1]]=Global_Index
                    Core=Core.replace(signal,f"[*:{Global_Index}]")
                elif ("X" in signal) or ("Y" in signal) or ("Z" in signal):
                    Global_Index+=1
                    mapping[signal[1:len(signal)-1]]=Global_Index+ChemOperator.max_index+1
                    Core=Core.replace(signal,f"[*:{Global_Index+ChemOperator.max_index+1}]")
        mapping["Max_Index"]=Global_Index+1
        return Core,mapping
    
    @staticmethod
    def StandardizeFrags(mapping:dict[str,int],headers,*frags):
        frags_dict={"Root":{},"Branch":{},"PaddingH":set()}
        Global_Index=mapping["Max_Index"]
        if len(frags)>1:
            if headers is None:
                raise ValueError("Need header to index frags")
            if (_range:=len(headers))!=len(frags):
                raise ValueError("the length of header and the length of frags can't match") 
            for index,header in enumerate(headers):
                if header not in mapping:
                    if '[*]' in frags[index]:
                        Log.Warning(f"{header} won't use in Core,because it has [*] but there is no {header} in the Core")
                    mapping[header]=Global_Index
                    Global_Index+=1
            for index in range(_range):
                h=headers[index]
                if not (frag:=frags[index]):
                    if ("X" in h) or ("Y" in h) or ("Z" in h):
                        raise EmptyPaddingError(f"{header} should be fulfil")
                    continue
                
                replace_index=mapping.get(h,None)
                IndexOthers=tuple(filter(lambda x:x in frag,mapping.keys()))
                for key_index in IndexOthers:
                    frag=frag.replace(key_index,f"*:{mapping[key_index]+90000}")
                
                if "[*]" in frag:
        
                    frag=frag.replace('[*]',f'[*:{replace_index}]')#换去默认的位点
                    frags_dict["Root"][replace_index]=frag
                    # else:
                    #     frags_dict["Branch"][replace_index+90000]=frag.replace("[*]",header)#补救一下
                elif ("X" in h) or ("Y" in h) or ("Z" in h):        
                    if '*' not in h:
                        frag=f"[*:{replace_index}]"+frag
                        frags_dict["Root"][replace_index]=frag
                else:
                    frags_dict["Branch"][replace_index+90000]=frag
                     # frags_dict["Branch"][replace_index+90000]=frag
            return frags_dict,mapping
        elif len(frags)==1:
            if "[*]" not in frags[0] and "H"!=frags[0]:
                raise ValueError("Default site has not [*]")
            return {"Root":{0:frags[0]}},mapping
        else:
            raise ValueError("Unknown Signal")
    
    @staticmethod
    def Concat_Link_(Core,data):
    
        Core_mol=Chem.MolFromSmiles(Core)
        Root=data["Root"]
        Branch=data.get("Branch",None)
        requirement={}#需求映射 index:(连接位点[已为邻位])
        replace_site={}#取代位点
        for core_atom in tuple(filter(lambda x:x.GetAtomicNum() == 0,Core_mol.GetAtoms())):
            core_atom:"Atom"
            if (site_index:=core_atom.GetAtomMapNum())>(ChemOperator.max_index-1):
                ids=replace_site.setdefault(site_index,[])
                ids.append(core_atom.GetIdx())
                continue
            local_list=requirement.setdefault(site_index,[])
            if len(neighbores:=core_atom.GetNeighbors())>1:
                raise Exception("The Core has uncertain site")
            ne:"Atom"=neighbores[0]
            local_list.append(ne.GetIdx())
        link=[]
        Replace=[]
        o_mol:"Mol"=None
        for index,frag in Root.items():#碎片检索循环
            if index>9999:
                mark=frag.split("]")[1]
                match(mark):
                    # 第1周期
                    case "H": 
                        index_atom = 1
                    # 第2周期
                    case "Li":
                        index_atom = 3
                    case "Be": 
                        index_atom = 4
                    case "B": 
                        index_atom = 5
                    case "C": 
                        index_atom = 6
                    case "N": 
                        index_atom = 7
                    case "O": 
                        index_atom = 8
                    case "F": 
                        index_atom = 9
                    case "Ne": 
                        index_atom = 10

                    # 第3周期
                    case "Na":
                        index_atom = 11
                    case "Mg": 
                        index_atom = 12
                    case "Al": 
                        index_atom = 13
                    case "Si": 
                        index_atom = 14
                    case "P": 
                        index_atom = 15
                    case "S": 
                        index_atom = 16
                    case "Cl":
                        index_atom = 17

                    # 第4周期 (常见)
                    case "K": 
                        index_atom = 19
                    case "Ca": 
                        index_atom = 20
                    case "Cr": 
                        index_atom = 24
                    case "Mn": 
                        index_atom = 25
                    case "Fe":
                        index_atom = 26
                    case "Co": 
                        index_atom = 27
                    case "Ni":
                        index_atom = 28
                    case "Cu":
                        index_atom = 29
                    case "Zn": 
                        index_atom = 30
                    case "Kr": 
                        index_atom = 36
                    case "I": 
                        index_atom = 53
                    case _:
                        raise Exception("Unknow state")
                Replace.append((index,index_atom))
                continue
            
            
            fmol=Chem.MolFromSmiles(frag)
            if fmol is None:
                raise Smiles2MolError(frag)
            atoms=tuple(filter(lambda x:x.GetAtomicNum() == 0,fmol.GetAtoms()))
            offset=Core_mol.GetNumAtoms() if o_mol is None else o_mol.GetNumAtoms()
            if len(atoms)>1 or (Branch is not None  and (len(Root)+len(Branch)))>1:#连接位点大于1
                for atom in atoms:
                    atom:"Atom"
                    core_index_list=requirement.get(atom.GetAtomMapNum(),None)
                    if core_index_list is None:#不是连接在母核上的位点先不管
                        continue
                    neighbores=atom.GetNeighbors()
                    if len(neighbores)>1:
                        raise ValueError("Neighbores has more than 1 site")
                    neighbore=neighbores[0]
                    for core_index in core_index_list:
                        link.append((core_index,neighbore.GetIdx()+offset,fmol.GetBondBetweenAtoms(neighbore.GetIdx(),atom.GetIdx()).GetBondType()))
                        o_mol= Chem.CombineMols(o_mol,fmol) if o_mol is not None else Chem.CombineMols(Core_mol,fmol)
                        offset+=fmol.GetNumAtoms()  
            else:
                atom=atoms[0]
                core_index_list=requirement.get(atom.GetAtomMapNum(),None)
                if core_index_list is None:
                    continue
                ne=atom.GetNeighbors()
                
                for core_index in core_index_list:
                    neighbore_index=ne[0].GetIdx()+offset
                    link.append((core_index,neighbore_index,fmol.GetBondBetweenAtoms(ne[0].GetIdx(),atom.GetIdx()).GetBondType()))
                    o_mol= Chem.CombineMols(o_mol,fmol) if o_mol is not None else Chem.CombineMols(Core_mol,fmol)
                    offset+=fmol.GetNumAtoms()

        rw_mol=RWMol(o_mol) if o_mol is not None else RWMol(Core_mol)
        for index,atom_index in Replace:
            for id in replace_site[index]:
                atom=rw_mol.GetAtomWithIdx(id)
                atom.SetAtomicNum(atom_index)
        for core_index,frag_index,bondType in link:
            rw_mol.AddBond(core_index,frag_index,bondType)
        atoms_to_remove = [atom.GetIdx() for atom in rw_mol.GetAtoms() if atom.GetAtomicNum() == 0 and atom.GetAtomMapNum()<10000]
        for idx in sorted(atoms_to_remove, reverse=True):
            rw_mol.RemoveAtom(idx)
        virtual_atom=tuple(filter(lambda x:x.GetAtomicNum() == 0,rw_mol.GetAtoms()))
        if len(virtual_atom)==0:
            return rw_mol.GetMol()
        else:
            o_mol=rw_mol.GetMol()
            link=[]

            focus_item=None

            receiver={}
            while True:
                if len(receiver)==0 and focus_item is not None and len(focus_item)==0:
                    rw_mol=RWMol(o_mol) 
                    for id_1,id_2,b_type in link:
                        rw_mol.AddBond(id_1,id_2,b_type)  
                    atoms_to_remove = [atom.GetIdx() for atom in rw_mol.GetAtoms() if atom.GetAtomicNum() == 0]
                    for idx in sorted(atoms_to_remove, reverse=True):
                        rw_mol.RemoveAtom(idx)      
                    return rw_mol.GetMol()      
                else:
                    if focus_item is None:
                        focus_item=[]
                        for atom in filter(lambda x:x.GetAtomicNum() == 0,o_mol.GetAtoms()):
                            if "H"==(exist:=Branch.get(atom.GetAtomMapNum(),"None")) or "[*]H"==exist:
                                focus_item.append((atom.GetAtomMapNum(),atom.GetIdx()))
                            elif exist!="None":
                                neighbores=atom.GetNeighbors()
                                if len(neighbores)>1:
                                    raise Exception("Has more than 1 neighbores in repeat")
                                focus_item.append((atom.GetAtomMapNum(),neighbores[0].GetIdx()))
                            else:
                                neighbores=atom.GetNeighbors()
                                if len(neighbores)>1:
                                    raise Exception("Has more than 1 neighbores in repeat receiver")
                                data=receiver.setdefault(atom.GetAtomMapNum(),list())
                                data.append((neighbores[0].GetIdx(),o_mol.GetBondBetweenAtoms(neighbores[0].GetIdx(),atom.GetIdx()).GetBondType()))
                        if len(Branch)==0:
                            rw_mol=RWMol(o_mol)
                            for k,values in receiver.items():
                                if len(values)>2:
                                    raise UncertainDockError(f"{k}:"+"has more than two dock site")
                                elif values[0][1]!=values[1][1]:
                                    raise UncertainDockError(f"{k}:"+"has different bond")
                                rw_mol.AddBond(values[0][0],values[1][0],values[0][1])
                            atoms_to_remove = [atom.GetIdx() for atom in rw_mol.GetAtoms() if atom.GetAtomicNum() == 0]
                            for idx in sorted(atoms_to_remove, reverse=True):
                                rw_mol.RemoveAtom(idx)      
                            return rw_mol.GetMol()  
                    num,index=focus_item.pop()
                    if num in receiver:
                        receiver_index,bondType=receiver[num].pop()
                        link.append((index,receiver_index,bondType))
                        if len(receiver[num])==0:
                            del receiver[num]
                    else:
                        if num not in Branch:
                            raise LackOfRError(f"{num%10000}"+":There is not {} in Table")
                        if Branch[num]=="H" or Branch[num]=="[*]H":
                            atom=o_mol.GetAtomWithIdx(index)
                            atom.SetAtomicNum(1)
                            atom.SetAtomMapNum(0)
                            continue
                        mol=Chem.MolFromSmiles(Branch[num])
                        if not mol:
                            raise Exception(f"A Error happend in {Branch[num]}")
                        for atom in filter(lambda x:x.GetAtomicNum() == 0,mol.GetAtoms()):#添加新块位点
                            neighbores=atom.GetNeighbors()
                            ne_idx=neighbores[0].GetIdx()
                            if len(neighbores)>1:
                                raise Exception("Has more than 1 neighbores in repeat receiver")

                            if atom.GetAtomMapNum()==num:
                                data=receiver.setdefault(num,list())
                                data.append((ne_idx+o_mol.GetNumAtoms(),mol.GetBondBetweenAtoms(atom.GetIdx(),ne_idx).GetBondType()))#receiver决定键的种类
                            else:
                                focus_item.append((atom.GetAtomMapNum(),ne_idx+o_mol.GetNumAtoms()))
                        o_mol= Chem.CombineMols(o_mol,mol) 
                        receiver_index,bondType=receiver[num].pop()
                        link.append((index,receiver_index,bondType))
                        if len(receiver[num])==0:
                            del receiver[num]
                                
    @staticmethod
    def StandardizeMol(mol:"Mol",Complete=True):
        rw_mol=RWMol(mol)
        if Complete:
            for atom in rw_mol.GetAtoms():
                atom:"Atom"
                if id:=atom.GetAtomMapNum()!=0:
                    atom.SetAtomMapNum(0)
        else:
            for atom in filter(lambda x:x.GetAtomicNum() == 0,rw_mol.GetAtoms()):
                atom:"Atom"
                if (id:=atom.GetAtomMapNum())==0:
                    atom.SetProp("_displayLabel", "R")
                elif id>9999:
                    count=id//10000
                    match(count):
                        case 1:
                            label+="X"
                        case 2:
                            label+="Y"
                        case 3:
                            label+="Z"
                    if (index:=id%10000)!=0:
                        label+=str(index)
                    atom.SetProp("_displayLabel",label)
                else:
                    atom.SetProp("_displayLabel", f"R{id}")
        return rw_mol.GetMol()

    @staticmethod
    def Show(mol,size=(300, 300),out_format=None,Complete=True):
        # mol=ChemOperator.StandardizeMol(mol,Complete)
        # 2. 生成分子图像（PIL Image）
        img = Draw.MolToImage(mol, size=size)
        
        # 3. 转换为QPixmap
        if out_format is QPixmap:
            qimage = ImageQt(img)  # 得到QImage
            pixmap = QPixmap.fromImage(qimage)
            return pixmap
        elif out_format is QIcon:
            qimage = ImageQt(img)  # 得到QImage
            pixmap = QPixmap.fromImage(qimage)
            return QIcon(pixmap)
        elif out_format is None:
            img.show()
            return mol
        
    @staticmethod
    def ShowCore(Core_Smiles:str,size:tuple[int,int]):
        header=ChemOperator.Quote.findall(Core_Smiles)
        frag=Core_Smiles
        mapping_table={}
        for index,data in enumerate(header,start=1):
            string=data[1:-1:]
            mapping_table[index]=string
            frag=frag.replace(data,f"[*:{index}]")
        mol=Chem.MolFromSmiles(frag)
        if mol is None:
            raise Smiles2MolError(Core_Smiles)
        for atom in filter(lambda x:x.GetAtomicNum() == 0,mol.GetAtoms()):
            if (data:=mapping_table.get(atom.GetAtomMapNum(),None)) is not None:
                atom:"Atom"
                if data=="F,Cl,Br,I":
                    data='X'
                atom.SetProp("_displayLabel", data)
                atom.SetAtomMapNum(0)
        return ChemOperator.Show(mol,size=size,out_format=QPixmap,Complete=True)
    @staticmethod
    def Combine(Core,Header,*Fragment,output=None,Size=(300,300)):
        if Fragment.count('')==len(Fragment):
            return None
        if "\-H" in Fragment or "H" in Fragment:
            if Fragment.count("\-H")==len(Fragment) or Fragment.count("H")==len(Fragment):
                return ChemOperator.Show(ChemOperator.ClearVirtual(Core),Complete=True,out_format=output,size=Size)
        try:
            smiles,mapping=ChemOperator.StandardizeCore(Core)
            data,mapping=ChemOperator.StandardizeFrags(mapping,Header,*Fragment)
            mol=ChemOperator.Concat_Link_(smiles,data)
            data=ChemOperator.StandardizeMol(mol)
            return ChemOperator.Show(data,Complete=True,out_format=output,size=Size)
        except LackOfRError as e:
            msg=str(e)
            if ":" in msg and len(total_msg:=msg.split(":"))==2: 
                name=tuple(filter(lambda k:str(mapping[k])==total_msg[0],mapping.keys()))
                if len(name)!=0:
                    reply = QMessageBox.warning(
                        None,                     
                        "Error",                    
                        total_msg[1].format(name[0]), 
                        QMessageBox.StandardButton.Ok ,  
                        QMessageBox.StandardButton.Ok  
                        )
        except EmptyPaddingError as e:
            data=str(e)
            reply = QMessageBox.warning(
                        None,                     
                        "Error",                    
                        data.center(max(len(data),30)), 
                        QMessageBox.StandardButton.Ok ,  
                        QMessageBox.StandardButton.Ok  
                        )

    @staticmethod
    def ClearVirtual(smiles:str):
        for original in ChemOperator.Quote.findall(smiles):
            smiles=smiles.replace(original,'[*]')
        mol=Chem.MolFromSmiles(smiles)
        rw_mol=RWMol(mol)
        atoms_to_H = [atom for atom in rw_mol.GetAtoms() if atom.GetAtomicNum() == 0]
        # for idx in sorted(atoms_to_remove, reverse=True):
        #     r
        #     rw_mol.RemoveAtom(idx)
        for atom in atoms_to_H:
            atom:"Atom"
            atom.SetAtomicNum(1)
        return rw_mol.GetMol()
    @staticmethod
    def Count(smiles:str):
        header=list(map(lambda x:x[1:-1] if "F,Cl,Br,I" not in x else "X",set(ChemOperator.Quote.findall(smiles))))
        if len(header)>1:
            def Sort(h):
                if len(h)==1:
                    match (h):
                        case "R":
                            return 0
                        case "X":
                            return 10000
                        case "Y":
                            return 20000
                        case "Z":
                            return 30000
                        case _:
                            raise Exception(f"Unclassification {h}")
                elif "R" in h:
                    index=int(h[1:])
                    return index
                elif "X" in h:
                    index=int(h[1:])
                    return index+10000
                elif "Y" in h:
                    index=int(h[1:])
                    return index+20000
                elif "Z" in h:
                    index=int(h[1:])
                    return index+30000
                elif "F,Cl,Br,I" in h:
                    return 10000
                else:
                    raise Exception(f"Unclassification {h}")
            header.sort(key=Sort)
            return header
        else:
            match (header[0]):
                case "R"|"*":
                    return ["R"]
                case "Y"|"Z":
                    return [header[0]]
                case "X"|'F,Cl,Br,I':
                    return ["X"]
                case _:
                    match (header[0][0]):
                        case "R"|"*":
                            return ["R"]
                        case "Y"|"Z":
                            return [header[0]]
                        case "X":
                            return ["X"]
    @staticmethod
    def ShowFragment(frag,size=(60,60)):
        if frag=="H" or frag=="":
            return None
        header=ChemOperator.Quote.findall(frag)
        mapping_table={}
        for index,data in enumerate(header,start=1):
            string=data[1:-1:]
            mapping_table[index]=string
            frag=frag.replace(data,f"[*:{index}]")
        mol=Chem.MolFromSmiles(frag)
        if mol is None:
            raise Smiles2MolError(frag)
        for atom in filter(lambda x:x.GetAtomicNum() == 0,mol.GetAtoms()):
            if (data:=mapping_table.get(atom.GetAtomMapNum(),None)) is not None:
                atom.SetProp("_displayLabel", data)
        return ChemOperator.Show(mol,size=size,out_format=QPixmap,Complete=True)

    @staticmethod
    def ShowNormalStructure(smiles,size=(300,300),out=False):
        mol_Structure=Chem.MolFromSmiles(smiles)
        if out:
            return ChemOperator.Show(mol_Structure,size=size,Complete=True,out_format=QPixmap)
        else:
            ChemOperator.Show(mol_Structure,size=size,Complete=True)
        


