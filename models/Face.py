import os, cv2, numpy as np
from insightface.app import FaceAnalysis
import warnings
import logging
logging.getLogger("onnxruntime").setLevel(logging.ERROR)
logging.getLogger("insightface").setLevel(logging.ERROR)
warnings.filterwarnings("ignore", category=UserWarning, module="onnxruntime")


def l2_normalize(x, eps=1e-10):
    return x / (np.linalg.norm(x, axis=-1, keepdims=True) + eps)

class IFace:
    def __init__(self, folder=None, threshold=0.35, name='buffalo_l',
                 ctx_id=0, det_size=(640, 640), autoload=True):
        self.folder = folder
        self.threshold = float(threshold)
        self.name = name
        self.ctx_id = int(ctx_id)
        self.det_size = tuple(det_size)

        self.app = FaceAnalysis(name=self.name)
        self.app.prepare(ctx_id=self.ctx_id, det_size=self.det_size)

        self.student_names = []        
        self.student_embeddings = None 

        if self.folder and autoload:
            self.enrollStudents()

    def enrollStudents(self):
        names = []
        embs = []

        for student_name in sorted(os.listdir(self.folder)):
            student_path = os.path.join(self.folder, student_name)
            if not os.path.isdir(student_path):
                continue

            embeddings = []
            for img_name in sorted(os.listdir(student_path)):
                img_path = os.path.join(student_path, img_name)
                img = cv2.imread(img_path)
                if img is None:
                    print(f"Could not read image {img_path}")
                    continue
                faces = self.app.get(img)
                if faces:
                    emb = np.asarray(faces[0].embedding, dtype=np.float32)
                    embeddings.append(emb)
                else:
                    print(f"No face detected in {img_path}")

            if embeddings:
                mean_emb = l2_normalize(np.mean(np.stack(embeddings, axis=0), axis=0).astype(np.float32))
                names.append(student_name)
                embs.append(mean_emb)
                print(f"Enrolled {student_name}")
            else:
                print(f"No faces found for {student_name}")

        if embs:
            self.student_names = names
            self.student_embeddings = np.stack(embs, axis=0).astype(np.float32)
        else:
            self.student_names = []
            self.student_embeddings = None

    def _mean_embedding_from_images(self, image_paths):

        embeddings = []
        for img_path in sorted(image_paths):
            img = cv2.imread(img_path)
            if img is None:
                continue
            faces = self.app.get(img)
            if faces:
                emb = np.asarray(faces[0].embedding, dtype=np.float32)
                embeddings.append(emb)
            else:
                print(f"No face detected in {img_path}")

        if not embeddings:
            return None 

        mean_emb = l2_normalize(
            np.mean(np.stack(embeddings, axis=0), axis=0).astype(np.float32)
        )
        return mean_emb

    def enroll_student(self, student_name: str, student_path: str = None,
                       image_paths: list | None = None, update: bool = True):

        if (student_path is None) == (image_paths is None):
            raise ValueError("Provide exactly one of student_path or image_paths")

        if image_paths is None:

            if not os.path.isdir(student_path):
                raise FileNotFoundError(f"Not a directory: {student_path}")
            image_paths = [
                os.path.join(student_path, f)
                for f in os.listdir(student_path)
                if os.path.isfile(os.path.join(student_path, f))
            ]

        mean_emb = self._mean_embedding_from_images(image_paths)
        if mean_emb is None:
            return False

        if self.student_embeddings is None or len(self.student_names) == 0:
            self.student_names = [student_name]
            self.student_embeddings = mean_emb.reshape(1, -1).astype(np.float32)
            return True

        if student_name in self.student_names:
            idx = self.student_names.index(student_name)
            if update:
                self.student_embeddings[idx] = mean_emb
                return True
            else:
                raise ValueError(f"Student '{student_name}' already exists. Set update=True to replace.")

        self.student_names.append(student_name)
        self.student_embeddings = np.vstack([self.student_embeddings, mean_emb.astype(np.float32)])
        return True

    def remove_student(self, student_name: str):
        if self.student_embeddings is None or not self.student_names:
            print("No students enrolled.")
            return False
        if student_name not in self.student_names:
            print(f"Student '{student_name}' not found.")
            return False

        idx = self.student_names.index(student_name)
        self.student_names.pop(idx)
        if len(self.student_embeddings) == 1:
            self.student_embeddings = None
        else:
            self.student_embeddings = np.delete(self.student_embeddings, idx, axis=0)
        print(f"Removed {student_name}")
        return True

    def list_students(self):
        return list(self.student_names) if self.student_names else []


    def recognizeStudent(self, img_path, annotate_out='annotated_group_photo.jpg'):
        group_img = cv2.imread(img_path)
        if group_img is None:
            raise RuntimeError(f"Could not read the group photo at {img_path}")

        faces_in_group = self.app.get(group_img)
        if not faces_in_group:
            return []

        identified_students = []
        if self.student_embeddings is None or len(self.student_names) == 0:
            return []

        ref = self.student_embeddings

        for face in faces_in_group:
            emb = np.asarray(face.embedding, dtype=np.float32)
            emb = l2_normalize(emb)


            sims = ref @ emb 

            dists = 1.0 - sims
            min_idx = int(np.argmin(dists))
            min_distance = float(dists[min_idx])
            identity = self.student_names[min_idx]

            if min_distance < self.threshold:
                
                #confidence
                best_sim = float(np.max(sims))
                thr_sim = 1.0 - self.threshold
                conf = (best_sim - thr_sim) / (1.0 - thr_sim)
                conf = max(0.0, min(1.0, conf))  # clamp to [0,1]
                
                identified_students.append({identity:conf})
                bbox = face.bbox.astype(int)
                cv2.rectangle(group_img, (bbox[0], bbox[1]), (bbox[2], bbox[3]), (0, 255, 0), 2)
                cv2.putText(
                    group_img, identity, (bbox[0], bbox[1] - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2
                )

        # print("\nstudents identified in the group photo:")
        # for student in sorted(set(identified_students)):
        #     print(student)

        # if annotate_out:
        #     cv2.imwrite(annotate_out, group_img)
        #     print(f"\nannotated group photo saved to {annotate_out}")

        return identified_students


    def save(self, path: str):
        if self.student_embeddings is None:
            raise RuntimeError("Nothing to save: no enrolled embeddings.")
        np.savez_compressed(
            path,
            names=np.array(self.student_names, dtype=object),
            embeddings=self.student_embeddings.astype(np.float32),
            threshold=np.array(self.threshold, dtype=np.float32),
            name=np.array(self.name, dtype=object),
            ctx_id=np.array(self.ctx_id, dtype=np.int32),
            det_w=np.array(self.det_size[0], dtype=np.int32),
            det_h=np.array(self.det_size[1], dtype=np.int32),
            version=np.array("iface_ckpt_v1", dtype=object),
        )

    def load(self, path: str):
        data = np.load(path, allow_pickle=True)
        self.student_names = list(data["names"].tolist())
        self.student_embeddings = data["embeddings"].astype(np.float32)
        self.threshold = float(data["threshold"])

    @classmethod
    def from_checkpoint(cls, path: str):
        data = np.load(path, allow_pickle=True)
        name = str(data["name"].item()) if data["name"].shape == () else str(data["name"])
        ctx_id = int(data["ctx_id"])
        det_size = (int(data["det_w"]), int(data["det_h"]))
        threshold = float(data["threshold"])

        obj = cls(folder=None, threshold=threshold, name=name, ctx_id=ctx_id, det_size=det_size, autoload=False)
        obj.student_names = list(data["names"].tolist())
        obj.student_embeddings = data["embeddings"].astype(np.float32)
        return obj
        
    def detect_and_annotate(self, img_path, out_path='annotated.jpg', return_data=False):
        img = cv2.imread(img_path)
        if img is None:
            raise RuntimeError(f"Could not read image {img_path}")

        faces = self.app.get(img)
        results = []

        has_enrolled = self.student_embeddings is not None and len(self.student_names) > 0
        ref = self.student_embeddings 

        for face in faces or []:
            emb = np.asarray(face.embedding, dtype=np.float32)
            emb = l2_normalize(emb)

            name = "Unknown"
            best_dist = 1.0
            best_sim = -1.0

            if has_enrolled:
                sims = ref @ emb 
                dists = 1.0 - sims
                j = int(np.argmin(dists))
                best_dist = float(dists[j])
                best_sim = float(sims[j])
                if best_dist < self.threshold:
                    name = self.student_names[j]

            x1, y1, x2, y2 = face.bbox.astype(int)
            color = (0, 200, 0) if name != "Unknown" else (0, 0, 200)
            cv2.rectangle(img, (x1, y1), (x2, y2), color, 2)

            label = f"{name}"
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.9, 4)
            cv2.putText(img, label, (x1 + 3, y1 - 6),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

            if return_data:
                results.append({
                    "bbox": [int(x1), int(y1), int(x2), int(y2)],
                    "name": name,
                    "distance": best_dist,
                    "similarity": best_sim
                })

        cv2.imwrite(out_path, img)

        return results if return_data else None
