package com.apiece.springboot_sns_sample.domain.postaction;

import com.apiece.springboot_sns_sample.domain.post.PostRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.stereotype.Service;

@Service
@RequiredArgsConstructor
public class PostActionService {

    private final PostActionRepository postActionRepository;
    private final PostRepository postRepository;

    public void record(Long userId, Long postId, PostActionType action) {
        if (postRepository.findByIdAndDeletedAtIsNull(postId).isEmpty()) {
            return;
        }
        try {
            postActionRepository.save(PostAction.create(userId, postId, action));
        } catch (DataIntegrityViolationException alreadyRecorded) {
        }
    }
}
