package com.apiece.springboot_sns_sample.domain.postaction;

import com.apiece.springboot_sns_sample.domain.post.Post;
import com.apiece.springboot_sns_sample.domain.post.PostRepository;
import org.junit.jupiter.api.Test;
import org.springframework.dao.DataIntegrityViolationException;
import java.util.Optional;
import static org.assertj.core.api.Assertions.assertThatCode;
import static org.mockito.Mockito.*;

class PostActionServiceTest {
    private final PostActionRepository postActionRepository = mock(PostActionRepository.class);
    private final PostRepository postRepository = mock(PostRepository.class);
    private final PostActionService postActionService = new PostActionService(postActionRepository, postRepository);

    @Test
    void ignoresActionAlreadyRecorded() {
        when(postRepository.findByIdAndDeletedAtIsNull(4L)).thenReturn(Optional.of(mock(Post.class)));
        when(postActionRepository.save(any())).thenThrow(new DataIntegrityViolationException("duplicate"));
        assertThatCode(() -> postActionService.record(7L, 4L, PostActionType.IMPRESSION)).doesNotThrowAnyException();
    }

    @Test
    void skipsMissingPost() {
        when(postRepository.findByIdAndDeletedAtIsNull(4L)).thenReturn(Optional.empty());
        postActionService.record(7L, 4L, PostActionType.CLICK);
        verifyNoInteractions(postActionRepository);
    }
}
