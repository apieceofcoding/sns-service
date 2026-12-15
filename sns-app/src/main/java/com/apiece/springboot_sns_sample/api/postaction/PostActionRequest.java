package com.apiece.springboot_sns_sample.api.postaction;

import com.apiece.springboot_sns_sample.domain.postaction.PostActionType;

public record PostActionRequest(PostActionType action, Long postId) {
}
